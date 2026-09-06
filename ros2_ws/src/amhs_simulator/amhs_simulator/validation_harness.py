"""Deterministic, finite-horizon AMHS KPI evaluation without ROS dependencies.

The demand manifest is authoritative for the measurement cohort. Adapters must
emit every request (including rejected requests) and declare active safety
monitors; this evaluator does not itself observe vehicle physics.
"""

import argparse
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path


SAFETY = ('collision', 'carrier_loss', 'deadlock')
TERMINALS = ('completed', 'failed', 'cancelled', 'rejected')
KINDS = ('requested', 'wait_started', 'wait_ended', 'run_closed') + TERMINALS + SAFETY


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _identifier(value):
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class Contract:
    scenario_id: str
    layout_version: str
    demand_version: str
    policy_version: str
    seed: int
    fleet_size: int
    measurement_start_s: float
    measurement_end_s: float
    drain_end_s: float
    expected_job_ids: tuple
    safety_monitors: tuple = ()
    completion_target: float = .99
    min_throughput_per_hour: float | None = None
    max_job_p95_s: float | None = None
    max_bottleneck_p95_s: float | None = None

    def __post_init__(self):
        for name in ('scenario_id', 'layout_version', 'demand_version', 'policy_version'):
            if not _identifier(getattr(self, name)):
                raise ValueError(name + ' must be a nonempty string')
        if type(self.seed) is not int or type(self.fleet_size) is not int or self.fleet_size < 1:
            raise ValueError('seed must be an integer and fleet_size a positive integer')
        times = (self.measurement_start_s, self.measurement_end_s, self.drain_end_s)
        if not all(_number(t) and t >= 0 for t in times) or not times[0] < times[1] <= times[2]:
            raise ValueError('require 0 <= measurement_start_s < measurement_end_s <= drain_end_s')
        if not _number(self.completion_target) or not 0 <= self.completion_target <= 1:
            raise ValueError('completion_target must be between zero and one')
        for name in ('min_throughput_per_hour', 'max_job_p95_s', 'max_bottleneck_p95_s'):
            value = getattr(self, name)
            if value is not None and (not _number(value) or value < 0):
                raise ValueError(name + ' must be finite and nonnegative or None')
        for name in ('expected_job_ids', 'safety_monitors'):
            value = getattr(self, name)
            if not isinstance(value, (tuple, list)) or not all(_identifier(x) for x in value):
                raise ValueError(name + ' must be a sequence of identifiers')
            if len(set(value)) != len(value):
                raise ValueError(name + ' must not contain duplicates')
            object.__setattr__(self, name, tuple(value))
        if not set(self.safety_monitors) <= set(SAFETY):
            raise ValueError('unrecognized safety monitor')


@dataclass(frozen=True)
class Event:
    event_id: str
    time_s: float
    kind: str
    job_id: str | None = None
    resource_id: str | None = None


def _json_safe(value):
    """Keep corrupt non-finite telemetry replayable using valid JSON."""
    if isinstance(value, float) and not math.isfinite(value):
        return {'non_finite': str(value)}
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_safe(item) for item in value]
    return value


def _p95(values):
    return sorted(values)[math.ceil(.95 * len(values)) - 1] if values else None


def _gate(status, reason):
    return {'status': status, 'reason': reason}


def _threshold(value, target, lower_is_better=False, eligible=True):
    if target is None:
        return _gate('NOT_EVALUATED', 'SLA is not configured')
    if value is None or not eligible:
        return _gate('NOT_EVALUATED', 'Missing or censored observations')
    passed = value <= target if lower_is_better else value >= target
    return _gate('PASS' if passed else 'FAIL', 'Observed value compared with configured SLA')


def evaluate(contract, events, simulator_snapshot=None):
    """Evaluate ordered events; invalid telemetry fails closed, never a KPI pass.

    Cohort requests fall in [measurement_start_s, measurement_end_s). Their
    outcomes are followed through drain_end_s, inclusive. Throughput counts
    all successful completions in the measurement window, including warmup WIP.
    P95 uses nearest rank; completed-job P95 is descriptive if any cohort job
    did not complete. Bottleneck P95 is the worst per-resource wait P95.
    """
    events = tuple(events)
    errors, jobs, waits, finished_waits = [], {}, {}, []
    seen, previous, closed = set(), -1, False
    incidents = dict.fromkeys(SAFETY, 0)
    for position, item in enumerate(events):
        label = 'event[' + str(position) + ']'
        if not isinstance(item, Event):
            raise TypeError('events must contain Event instances')
        if (not _identifier(item.event_id) or item.event_id in seen or
                not _number(item.time_s) or item.time_s < previous or
                not 0 <= item.time_s <= contract.drain_end_s or item.kind not in KINDS or closed):
            errors.append(label + ': invalid ID, time, kind, ordering or event after closure')
            continue
        seen.add(item.event_id)
        previous = item.time_s
        if item.kind == 'run_closed':
            closed = True
            if item.time_s != contract.drain_end_s or item.job_id is not None or item.resource_id is not None:
                errors.append(label + ': run_closed must mark the exact drain horizon')
        elif item.kind in SAFETY:
            incidents[item.kind] += 1
        elif not _identifier(item.job_id):
            errors.append(label + ': job identifier required')
        elif item.kind == 'requested':
            if item.job_id in jobs:
                errors.append(label + ': duplicate request')
            else:
                jobs[item.job_id] = {'requested_s': item.time_s, 'state': 'unfinished', 'terminal_s': None}
        elif item.job_id not in jobs or jobs[item.job_id]['state'] != 'unfinished':
            errors.append(label + ': event requires a live requested job')
        elif item.kind in TERMINALS:
            if any(key[0] == item.job_id for key in waits):
                errors.append(label + ': terminal job still has an open wait')
            jobs[item.job_id].update(state=item.kind, terminal_s=item.time_s)
        elif not _identifier(item.resource_id):
            errors.append(label + ': wait requires a resource identifier')
        else:
            key = (item.job_id, item.resource_id)
            if item.kind == 'wait_started':
                if key in waits:
                    errors.append(label + ': duplicate wait start')
                else:
                    waits[key] = item.time_s
            elif key not in waits:
                errors.append(label + ': wait ended without start')
            else:
                finished_waits.append((item.job_id, item.resource_id, item.time_s - waits.pop(key)))
    if not closed:
        errors.append('run_closed at the drain horizon is required')
    cohort = {job_id: job for job_id, job in jobs.items()
              if contract.measurement_start_s <= job['requested_s'] < contract.measurement_end_s}
    if set(cohort) != set(contract.expected_job_ids):
        errors.append('measurement cohort differs from the authoritative demand manifest')

    result = {'schema_version': 1, 'contract': _json_safe(asdict(contract)),
              'events': [_json_safe(asdict(item)) for item in events],
              'errors': errors, 'metrics': {}, 'gates': {},
              'final_snapshot': {'time_s': previous, 'jobs': jobs,
                                 'open_waits': [{'job_id': j, 'resource_id': r, 'started_s': t}
                                                for (j, r), t in sorted(waits.items())]}}
    if simulator_snapshot is not None:
        result['simulator_snapshot'] = _json_safe(simulator_snapshot)
        if simulator_snapshot != result['final_snapshot']:
            errors.append('simulator snapshot differs from event ledger')
    gates = result['gates']
    gates['integrity'] = _gate('FAIL' if errors else 'PASS', '; '.join(errors) if errors else 'Event ledger reconciled with demand manifest')
    if errors:
        for name in ('completion', 'throughput', 'job_p95', 'bottleneck_p95', 'safety'):
            gates[name] = _gate('NOT_EVALUATED', 'Invalid telemetry')
    else:
        counts = {state: sum(job['state'] == state for job in cohort.values())
                  for state in TERMINALS + ('unfinished',)}
        durations = [job['terminal_s'] - job['requested_s'] for job in cohort.values()
                     if job['state'] == 'completed']
        by_resource = {}
        for job_id, resource, duration in finished_waits:
            if job_id in cohort:
                by_resource.setdefault(resource, []).append(duration)
        resource_metrics = {resource: {'count': len(values), 'mean_s': sum(values) / len(values),
                                       'p95_s': _p95(values)} for resource, values in sorted(by_resource.items())}
        open_wait_count = sum(job_id in cohort for job_id, _ in waits)
        completed_in_window = sum(job['state'] == 'completed' and
                                  contract.measurement_start_s <= job['terminal_s'] < contract.measurement_end_s
                                  for job in jobs.values())
        metrics = dict(counts, requested=len(cohort), completion_rate=counts['completed'] / len(cohort) if cohort else None,
                       transport_throughput_per_hour=completed_in_window * 3600 /
                       (contract.measurement_end_s - contract.measurement_start_s),
                       completed_job_mean_s=sum(durations) / len(durations) if durations else None,
                       completed_job_p95_s=_p95(durations),
                       latency_censored=counts['completed'] != len(cohort),
                       unfinished_waits=open_wait_count, resources=resource_metrics,
                       bottleneck_wait_p95_s=max((m['p95_s'] for m in resource_metrics.values()), default=None),
                       safety_incidents=incidents)
        result['metrics'] = metrics
        gates['completion'] = _threshold(metrics['completion_rate'], contract.completion_target)
        gates['throughput'] = _threshold(metrics['transport_throughput_per_hour'], contract.min_throughput_per_hour)
        gates['job_p95'] = _threshold(metrics['completed_job_p95_s'], contract.max_job_p95_s, True,
                                     not metrics['latency_censored'])
        gates['bottleneck_p95'] = _threshold(metrics['bottleneck_wait_p95_s'], contract.max_bottleneck_p95_s,
                                            True, not open_wait_count and not metrics['latency_censored'])
        gates['safety'] = (_gate('FAIL', 'Safety incident observed') if any(incidents.values()) else
                           _gate('PASS', 'Declared monitors observed zero incidents') if set(contract.safety_monitors) == set(SAFETY) else
                           _gate('NOT_EVALUATED', 'Required safety monitors were not all declared'))
    statuses = {gate['status'] for gate in gates.values()}
    result['status'] = 'FAIL' if 'FAIL' in statuses else 'NOT_EVALUATED' if 'NOT_EVALUATED' in statuses else 'PASS'
    return result


def compare_runs(reference, candidate):
    """Return candidate-minus-reference deltas only for comparable valid runs.

    PASS means a valid comparison, not an acceptance or improvement verdict.
    Policy version may differ; all other contract fields must match exactly.
    """
    conditions = lambda run: {k: v for k, v in run['contract'].items() if k != 'policy_version'}
    if conditions(reference) != conditions(candidate):
        return {'status': 'NOT_EVALUATED', 'reason': 'Run conditions differ', 'deltas': {}}
    if any(run['gates'][name]['status'] != 'PASS' for run in (reference, candidate)
           for name in ('integrity', 'safety', 'completion')):
        return {'status': 'NOT_EVALUATED', 'reason': 'Integrity, safety and completion must pass', 'deltas': {}}
    if any(run['metrics']['latency_censored'] or run['metrics']['unfinished_waits'] for run in (reference, candidate)):
        return {'status': 'NOT_EVALUATED', 'reason': 'Censored observations', 'deltas': {}}
    names = ('completion_rate', 'transport_throughput_per_hour', 'completed_job_p95_s', 'bottleneck_wait_p95_s')
    deltas = {name: candidate['metrics'][name] - reference['metrics'][name]
              for name in names if reference['metrics'][name] is not None and candidate['metrics'][name] is not None}
    return {'status': 'PASS', 'reason': 'Comparable runs; deltas are descriptive, not an improvement gate', 'deltas': deltas}


def write_artifact(path, result):
    """Persist a complete replay bundle; never replace different existing data."""
    path = Path(path)
    content = json.dumps(result, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + '\n'
    if path.exists():
        if path.read_text(encoding='utf-8') == content:
            return
        raise FileExistsError(str(path))
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(content)


def replay(path):
    """Recalculate from stored contract/events; cached metrics are not trusted."""
    source = json.loads(Path(path).read_text(encoding='utf-8'))
    if source.get('schema_version') != 1:
        raise ValueError('unsupported harness artifact schema_version')
    return evaluate(Contract(**source['contract']), [Event(**item) for item in source['events']],
                    simulator_snapshot=source.get('simulator_snapshot'))


def main(argv=None):
    parser = argparse.ArgumentParser(description='Replay an AMHS harness artifact')
    parser.add_argument('artifact')
    args = parser.parse_args(argv)
    try:
        result = replay(args.artifact)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, 'Cannot replay artifact: ' + str(error) + '\n')
    print(json.dumps(result, sort_keys=True, ensure_ascii=True, allow_nan=False))
    return {'PASS': 0, 'FAIL': 1, 'NOT_EVALUATED': 2}[result['status']]


if __name__ == '__main__':
    raise SystemExit(main())
