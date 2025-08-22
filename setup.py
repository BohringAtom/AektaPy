from setuptools import setup, find_packages

setup(
    name='AektaPy',
    author='Steffen Winkler',
    author_email="s.winkler@bioc.uzh.ch",
    version='0.1',
    packages=find_packages(),
    include_package_data=True,
    python_requires='>=3.6'
)