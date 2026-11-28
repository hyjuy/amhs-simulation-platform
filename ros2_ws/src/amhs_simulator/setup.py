from setuptools import setup


package_name = "amhs_simulator"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml", "README.md"]),
    ],
    install_requires=["setuptools"],
    entry_points={"console_scripts": ["station_runtime = amhs_simulator.station_runtime:main",
                                         "fleet_runtime = amhs_simulator.fleet_runtime:main",
                                         "fleet_validation = amhs_simulator.fleet_validation:main"]},
    zip_safe=True,
    maintainer="AMHS Simulation Platform Team",
    maintainer_email="team@example.invalid",
    description="2D AGV functional-validation domain for AMHS simulation.",
    license="Apache-2.0",
)
