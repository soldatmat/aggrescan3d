# README #
This is a repository for Aggrescan3D standalone application. 
# Please note that the application is still in development so the wiki page might not be consistent with the program itself.
# Run aggrescan -h to see a full list of currently implemented options.

## Detailed instructions and tutorials are provided on [Aggrescan3D WIKI PAGE](https://bitbucket.org/lcbio/aggrescan3d/wiki/Home) ##

-------------------------------------------

# INSTALLATION #


###To install Aggrescan3D:

####1 Clone this repository
####2 Change directory to the program's directory: 

```
#!bash

cd aggrescan3d
```
####3 Depending on your privileges you might want to install Aggrescan3D systemwide run:

```
#!bash

python setup.py install
```

#### You can also install the program locally:

```
#!bash
python setup.py install --prefix=<PATH>
```

Make sure you can write to <PATH> and that <PATH> is in $PYTHONPATH

### To run Aggrescan3D simply type:

```
#!bash
aggrescan
```

For a quick overview on program options and functionality please read and run provided configReadme.ini file and carefully go through the output it produces. 
