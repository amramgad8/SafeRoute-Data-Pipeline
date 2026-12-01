from setuptools import find_packages, setup

setup(
    name="my_pipeline",
    packages=find_packages(exclude=["my_pipeline_tests"]),
    install_requires=[
        "dagster",
        "dagster-cloud",
        "dagster-dbt",
        "requests",
    ],
    extras_require={"dev": ["dagster-webserver", "pytest"]},
)
