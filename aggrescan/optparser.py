'''Module that handles argument parsing and stores default program options'''
import argparse
from os import getcwd
from os.path import abspath
import json
import re
import logger
from pkg_resources import resource_filename


_name = "AggParser"

_shorts = {
    'p' : 'protein',
    'd' : 'dynamic',
    'm' : 'mutate',
    'dist': 'distance',
    'w' : 'work_dir',
    'ow': 'overwrite',
    'v' : 'verbose',
    'ch': 'chain',
    'novalue':'pymol'
}

def parse(options):
    parser= argparse.ArgumentParser(
        description ='Aggrescan 3D standalone application. Please read and run configReadme.ini to test if the program works.')


    parser.add_argument('-c',
                        '--config_file',
                        metavar='',
                        type=str,
                        help='''Input file with specified config options. One can specify a config file and some additional flags
                            Command line options have priority over config file. 
                            It is necessary to provide a mutation table in a file if one wants to use the mutation option
                            For further help on creating config files please refer to configReadme.ini''')

    parser.add_argument('-i',
                        '--protein',
                        metavar='',
                        type=str,
                        help='Input pdb code or a path to file on which the simulation is performed')

    parser.add_argument('-d',
                        '--dynamic',
                        default=False,
                        action='store_true',
                        help='Not yet implemented')

    parser.add_argument('-m',
                        '--mutate',
                        metavar='',
                        default=False,
                        help='''If you want to use mutants in your simulations please use this option 
                            to provide a mutation table within an options file. Short example:
                            {'idx': '1', 'chain': 'A', 'oldres': 'M', 'newres': 'W'}
                            {'idx': '2', 'chain': 'B', 'oldres': 'T', 'newres': 'P'}
                            Please make sure each mutant is separated by a newline. 
                             ''')

    parser.add_argument('-dist',
                        '--distance',
                        metavar='',
                        default=10,
                        type=int,
                        help='Distance cutoff for naccess calculations. Default: 10' )

    parser.add_argument('-w',
                        '--work_dir',
                        metavar='',
                        default=getcwd(),
                        type=str,
                        help="Sets the directory in which the simulation is performed")

    parser.add_argument('-ow',
                        '--overwrite',
                        default=False,
                        action='store_true',
                        help="""If the working directory already exists and contains an output.pdb file 
                        this will stop the program to prevent overwriting possible results that might be there""")

    parser.add_argument('-v',
                        '--verbose',
                        metavar='',
                        default=1,
                        type=int,
                        help="""Sets the verbosity of the program 
                        -1 for silent mode (only critical messages) and 3 for maximum verbosity. 
                        Verbosity level 3 might raise some Exceptions that would otherwise only be logged as critical messages""")

    parser.add_argument('-ch',
                        '--chain',
                        metavar='',
                        default='',
                        type=str,
                        help="""Currently not implemented""")

    parser.add_argument('--pymol',
                        default=False,
                        action='store_true',
                        help="""Coming soon""")

    parser.add_argument('-n',
                        '--naccess',
                        default=False,
                        action='store_true',
                        help="""Probably temporary - run the simulation with naccess instead of freeSasa""")

    read = parser.parse_args(options)
    data,mut = [],[]
    if read.config_file:
        data,mut = parseConfigFile(read.config_file)

    data.extend(options)
    read = parser.parse_args(data)

    magic = resource_filename('aggrescan','data/program_dir.txt')
    with open(magic,'r') as f:
        program_dir = f.read().strip()

    options = {
        'protein' : read.protein,
        'dynamic' : read.dynamic,
        'mutate'  : mut,
        'distance': read.distance,
        'work_dir': read.work_dir,
        'overwrite': read.overwrite,
        'verbose' : read.verbose,
        'chain'   : read.chain,
        'pymol'   : read.pymol,
        'naccess' : read.naccess,
        'program_dir' : program_dir
    }

    return options

def parseConfigFile(filename):
    parsed = []
    OPTIONRE = re.compile(
        r'(?P<option>[^:=]*)'
        r'[:=]'
        r'(?P<value>.*)$'
    )
    MUTRE = re.compile(r'\{+.+\}+')
    path = abspath(filename)
    logger.debug(module_name=_name,msg="Parsing data from: %s" % path)
    toMutate = []
    try:
        with open(path, 'r') as f:
            for line in f:
                if line == '' or line[0] in ';#\n':
                    continue
                elif MUTRE.search(line):
                    try:
                        mutation = MUTRE.findall(line)[0]
                        mutation = re.sub("\'","\"",mutation)
                        toMutate.append(json.loads(mutation))
                    except Exception as e:
                        logger.critical(module_name=_name,msg="Error while loading the mutation table in line:\n %s" % line.strip("\n"))
                        logger.exit_program(module_name=_name,msg="Failed to properly load config file. Quitting.",exc=e)
                else:
                    match = OPTIONRE.match(line)
                    if match:
                        option, value = match.groups()
                        option = option.strip()
                        if option in _shorts.values():
                            if value.strip() != "True":
                                parsed.append("--"+option)
                                parsed.append(value.strip())
                            else:
                                parsed.append("--"+option)
                        elif option in _shorts.keys():
                            if value.strip() != "True":
                                parsed.append("-"+option)
                                parsed.append(value.strip())
                            else:
                                parsed.append("-"+option)

                        else:
                            logger.warning(module_name=_name,msg="option: %s seen in config file not recognized" % option)
                    elif line.strip() in _shorts.values():
                        parsed.append("--"+line.strip())
                    elif line.strip() in _shorts.keys():
                        parsed.append("-"+line.strip())
                    else:
                        logger.warning(module_name=_name, msg="line: %s couldn't be parsed" % line.strip("\n"))

    except IOError as e:
        logger.exit_program(module_name=_name, msg="Could not load the file %s" % path, exc=e)
    return parsed,toMutate
