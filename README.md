# README #
This is a repository for Aggrescan3D standalone application. 
# Please note that the application is still in development so the wiki page might not be consistent with the program itself.
# Run aggrescan -h to see a full list of currently implemented options.

## Detailed instructions and tutorials are provided on [Aggrescan3D WIKI PAGE](https://bitbucket.org/lcbio/aggrescan3d/wiki/Home) ##

-------------------------------------------

# INSTALLATION #


###To install Aggrescan3D:

####1 Clone this repository  
```
#!bash

git clone https://bitbucket.org/lcbio/aggrescan3d.git
```
If you do not have git installed do so either via `apt` (Debian-based unix like Ubuntu):
```
#!bash

sudo apt install git-all
```
Or via `dnf` for RPM based distributions (like fedora or CentOS):
```
#!bash

sudo dnf install git-all
```

####2 Change directory to the program's directory: 

```
#!bash

cd aggrescan3d
```
####3 Depending on your privileges you might want to install Aggrescan3D systemwide run:

```
#!bash

sudo python setup.py install
```

#### You can also install the program locally:

```
#!bash
python setup.py install --prefix=<PATH>
```

Make sure you can write to <PATH> and that <PATH> is in $PYTHONPATH

##### Possible issues
If you do not have setuptools installed do so with 
```
#!bash
pip install setuptools
```

If you do not have pip installed you can do that with 
```
#!bash
sudo apt-get install python-pip
sudo pip install --upgrade pip 
```

Or go to [pip's web page](https://pip.pypa.io/en/stable/installing/) and follow the instructions there. 
### To run Aggrescan3D simply type:

```
#!bash
aggrescan -h
```

### To run the graphical environment:
```
#!bash
python runserver.py
```
##### Then open your internet browser and go to 0.0.0.0:5000/

### To check if everything went well: 

For a quick overview on program options and functionality please read and run provided configReadme.ini file and carefully go through the output it produces when run with 
```
#!bash
aggrescan -c configReadme.ini
```

