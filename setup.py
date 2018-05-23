from setuptools import setup
import os, sys

_installation_path = os.path.abspath(os.path.join(os.getcwd(),"aggrescan","data"))
try:
    os.mkdir("data")
except OSError as e:
    if os.path.exists("data") and not os.path.isfile("data"):
        pass
    else:
        print "Could not create data folder, perhaps you do not have writing permissions?"
        sys.exit(1)

with open(os.path.join(_installation_path, "program_dir.txt"),"w") as f:
    f.write(_installation_path)

setup(
    name='Aggrescan3D',
    version='0.9.1',
    packages=['aggrescan'],
    url='https://bitbucket.org/lcbio/aggrescan3d',
    license='free for non-commercial users',
    author='Laboratory of Computational Biology',
    description='Aggrescan3D standalone application',
    install_requires=['numpy', 'matplotlib>=2.0', 'requests'],
    entry_points={
        'console_scripts': [
            'aggrescan = aggrescan.__main__:run_program'
        ]
    },
    package_data={'aggrescan': ['data/program_dir.txt']}
)
