"""Regression: unresponsive GUI cleanup must terminate without losing results."""
import subprocess
import sys
import unittest
from check_industrial_handover import stop_process

class ProcessCleanupTests(unittest.TestCase):
    def test_unresponsive_process_is_killed_with_bounded_wait(self):
        code="import signal,time;signal.signal(signal.SIGINT,signal.SIG_IGN);signal.signal(signal.SIGTERM,signal.SIG_IGN);print('ready',flush=True);time.sleep(30)"
        process=subprocess.Popen([sys.executable,"-c",code],start_new_session=True,stdout=subprocess.PIPE,text=True)
        try:
            self.assertEqual(process.stdout.readline().strip(),"ready")
            stop_process(process,delays=(.05,.05,2))
            self.assertIsNotNone(process.poll())
            stop_process(process,delays=(.05,.05,2))
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            process.stdout.close()

if __name__=="__main__":
    unittest.main()
