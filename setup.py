from setuptools import setup
import os

_installation_path = os.path.abspath(os.path.join(os.getcwd(),"aggrescan","data"))
print _installation_path

try:
    os.mkdir("data")
except OSError as e:
    if os.path.exists("data") and not os.path.isfile("data"):
        pass
    else:
        print "Could not create data folder, perhaps you do not have writing permissions?"


with open(os.path.join(_installation_path,"program_dir.txt"),"w") as f:
    f.write(_installation_path)

setup(
    name='Aggrescan3D',
    version='0.1',
    packages=['aggrescan'],
    url='https://bitbucket.org/lcbio/aggrescan3d',
    license='free for non-commercial users',
    author='Laboratory of Computational Biology',
    description='Aggrescan3D standalone application',
    entry_points={
        'console_scripts': [
            'aggrescan = aggrescan.__main__:runProgram'
        ]
    },
    package_data={'aggrescan': ['data/program_dir.txt']}
)
