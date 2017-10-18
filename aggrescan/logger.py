import os,sys
from time import time, strftime, gmtime
import textwrap
import traceback as trace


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

    0: "CRITICAL",
    1: "WARNING",
    2: "INFO",
    3: "OUT FILES",
    4: "DEBUG"
}

color_prefix = {
    0: colors["red"] + "[CRITICAL]" + colors["end"],
    1: colors["yellow"] + "[WARNING]" + colors["end"],
    2: colors["blue"] + "[INFO]" + colors["end"],
    3: colors["purple"] + "[OUT FILES]" + colors["end"],
    4: colors["green"] + "[DEBUG]" + colors["end"],
}

_init_time = time()
log_level = 1
color = sys.stderr.isatty()
stream = sys.stderr
if color: prefix = color_prefix
else: prefix = log_levels

def setup_logger(new_level,new_stream):
    """

    :param new_level: int between 0 and 4 deciding on how verbose the program should be
    :return:
    """
    global log_level,stream
    if new_stream != "sys.stderr" :
        stream = open(new_stream,"a+")
    if type(new_level) is int and new_level < 5 and new_level >= 0:
        log_level = new_level
    else:
        warning(module_name=_name,msg="Verbose should be a number between 0 and 4")
    info(module_name=_name ,msg="Verbosity set to: " + str(log_level) + " - " + log_levels[log_level])


def coloring(color_name = "blue", msg = ""):
    if color:
        return colors[color_name] + msg + colors["end"]
    return msg

def log(module_name = "MISC", msg = "Processing ", l_level = 1, out = stream):
    out = stream # TODO make the default work like that, also change coloring to account for file changes, also logfile in working dir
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
    log(module_name=module_name, msg=msg, l_level=0)

def warning(module_name = "Logger", msg = ""):
    log(module_name=module_name, msg=msg, l_level=1)

def info(module_name = "Logger", msg = ""):
    log(module_name=module_name, msg=msg, l_level=2)

def log_file(module_name = "Logger", msg = ""):
    log(module_name=module_name, msg=msg, l_level=3)

def debug(module_name = "Logger", msg = ""):
    log(module_name=module_name, msg=msg, l_level=4)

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
    """
    Exits the program, depending on options might do it quietly, raise, or print traceback
    :param module_name: string with  the calling module's name
    :param msg: string, message to be printed when the program exits
    :param traceback: bool, if log level is high traceback will be printed
    :param exc: a specific exception passed by the caller
    :return:
    """
    critical(module_name=module_name,msg=msg)
    if log_level > 3 and traceback:
        if exc:
            debug(module_name=module_name, msg="Exception caught. Printing traceback:")
            for line in trace.format_stack():
                stream.write(line)
        else:
            raise
    sys.exit(1)

def close_log():
    if stream is not sys.stderr:
        stream.close()
