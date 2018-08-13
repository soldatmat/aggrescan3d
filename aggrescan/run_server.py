import os


def run_server():
    os.chdir(os.path.join(os.path.expanduser("~"), "a3d_standalone"))
    try:
        from a3d_gui import app
        app.run(host='0.0.0.0', debug=True)
    except ImportError:     # The exception is caught in __init__ but this script raises its own when the import fails
        pass                # Or smth I might not know what exactly happens
