from setuptools import setup, find_packages

setup(
    name="godmode",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "psutil>=5.9.0",
        "pyfiglet>=1.0.0",
    ],
    entry_points={
        "console_scripts": [
            "godmode=godmode.main:main",
        ],
    },
    python_requires=">=3.9",
)
