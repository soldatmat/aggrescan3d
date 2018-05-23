# README #
This is a repository for Aggrescan3D standalone application. 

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

###### Alternatively 
Download [the latest release](https://bitbucket.org/lcbio/aggrescan3d/downloads/) as a tar.gz file.   
Then go to the folder where the file was saved (`~/Downloads`  by default) and then install it using pip:
```
#!bash
pip install aggrescan-x-x-x.tar.gz
```
Or unpack the archive and proceed to install as with a cloned repository (in fact it is a cloned repository):
```
#!bash
tar xf aggrescan-x-x-x.tar.gz 
```


####2 Change directory to the program's directory: 

```
#!bash

cd aggrescan3d
```

###### If you already have Aggrescan3D installed you can check if it's the latest version (recommended) by:

```
#!bash
git pull
```
Then proceed as with regular installation. 

####3 Depending on your privileges you might want to install Aggrescan3D systemwide run:

```
#!bash

sudo python setup.py install
```

#### You can also install the program for the current user:

```
#!bash
python setup.py install --user
```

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
aggrescan 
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

