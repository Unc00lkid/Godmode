from setuptools import setup, find_packages

setup(
    name="godmode",
    version="0.2.0",
    description="GODMODE — adaptive cross-platform terminal system control utility",
    packages=find_packages(),
    install_requires=[
        "psutil>=5.9.0",
    ],
    entry_points={
        "console_scripts": [
            "godmode=godmode.main:main",
        ],
    },
    python_requires=">=3.9",
)
