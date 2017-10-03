import os,sys
from time import time, strftime, gmtime
import textwrap
#TODO zmienic na 0-4
_name = "Logger"

colors = {
    "blue": '\033[94m',
    "yellow": '\033[93m',
    'green': '\033[92m',
    'red': '\033[91m',
    'light_blue': '\033[96m',
    'purple': '\033[95m',
    'end': '\033[0m',
}

log_levels = {

   -1: "CRITICAL",
    0: "WARNING",
    1: "INFO",
    2: "OUT FILES",
    3: "DEBUG"
}

color_prefix = {
   -1: colors["red"] + "[CRITICAL]" + colors["end"],
    0: colors["yellow"] + "[WARNING]" + colors["end"],
    1: colors["blue"] + "[INFO]" + colors["end"],
    2: colors["purple"] + "[OUT FILES]" + colors["end"],
    3: colors["green"] + "[DEBUG]" + colors["end"],
}

_init_time = time()
log_level = 1
color = sys.stderr.isatty()
stream = sys.stderr
if color: prefix = color_prefix
else: prefix = log_levels

def setup_log_level(new_level):
    """

    :param new_level: int between -1 and 3 deciding on how verbose the program should be
    :return:
    """
    global log_level
    if type(new_level) is int and new_level < 4 and new_level >= -1:
        log_level = new_level
    else:
        warning(module_name=_name,msg="Verbose should be a number between -1 and 3")
    info(module_name=_name ,msg="Verbosity set to: " + str(log_level) + " - " + log_levels[log_level])

def coloring(color_name = "blue", msg = ""):
    if color:
        return colors[color_name] + msg + colors["end"]
    return msg

def log(module_name = "MISC", msg = "Processing ", l_level = 1, out = stream):
    if l_level <= log_level:
        t = gmtime(time() - _init_time)
        if len(msg) < 76:
            msg = '%-20s %-19s%-75s %s\n' % (
                prefix[l_level] , coloring(msg=module_name+":",color_name='light_blue') , msg,strftime('(%H:%M:%S)', t))
            out.write(msg)
            out.flush()
        else:
            lines = textwrap.wrap(msg,width=75)
            firstLine = '%-20s %-19s%-75s \n' % (prefix[l_level] , coloring(msg=module_name+":",color_name='light_blue') , lines[0])
            out.write(firstLine)
            for lineNumber in xrange(1,len(lines)-1):
                line = '%-22s%-75s \n' % (" ", lines[lineNumber])
                out.write(line)
            finalLine = '%-22s%-75s %s\n' % (" ", lines[-1], strftime('(%H:%M:%S)', t))
            out.write(finalLine)
            out.flush()

def critical(module_name ="Logger", msg = ""):
    log(module_name=module_name, msg=msg, l_level=-1)

def warning(module_name = "Logger", msg = ""):
    log(module_name=module_name, msg=msg, l_level=0)

def info(module_name = "Logger", msg = ""):
    log(module_name=module_name, msg=msg, l_level=1)

def log_file(module_name = "Logger", msg = ""):
    log(module_name=module_name, msg=msg, l_level=2)

def debug(module_name = "Logger", msg = ""):
    log(module_name=module_name, msg=msg, l_level=3)

def to_file(filename='',content='',msg='',allowErr=True,traceback=True,exc=None):
    """

    :param filename: path for the file to be saved
    :param content: a string to be saved (be careful not to pass a string that is too long
    :param msg: optional: a message to be logged
    :param allowErr: if True a warning will be logged on OSError, if False program exit call will be made
    :param traceback: if True an Exception will be raised on exit call
    :return:
    """
    if filename and content:
        filename = os.path.abspath(filename)
        try:
            if os.path.isfile(filename): log_file(module_name=_name,msg = "Overwriting %s" % filename)
            with open(filename,'w') as f:
                f.write(content)
        except IOError:
            if allowErr:
                warning(module_name=_name,msg ="IOError while writing to: %s" % filename)
            else:
                exit_program(module_name=_name,msg ="IOError while writing to: %s" % filename,traceback=traceback,exc=exc)
    if msg:
        log_file(module_name=_name,msg = msg)

def exit_program(module_name =_name, msg="Shutting down",traceback=True,exc=None):
    '''In debug mode Exception is raised unless specifically prevented '''
    critical(module_name=module_name,msg=msg)
    if log_level > 2 and traceback:
        debug(module_name=module_name, msg="Raising Exception to provide traceback")
        if exc:
            raise exc
        else:
            raise Exception()
    sys.exit(1)




