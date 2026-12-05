
from .cmd_formats import *
from ..common.common_imports import *
def display_help_messages_md():
    def ReadLocal(filename: str):
        long_des = ""
        with open(filename, "r") as file_:
            long_des = file_.read()
        return long_des
    # return
    from rich.console import Console
    from rich.markdown import Markdown
    print(Path().parent)
    content_md = ReadLocal(str(Path() / Path().parent / "README.md"))
    console = Console()
    # print(content_md)
    md = Markdown(content_md)
    console.print(md)
    return content_md
    # content_md = str(content_md).encode('utf8')
    # md = Markdown(str(content_md))
    # console.print(md)
def display_help_messages():
    from .current_menu_message import current_menu_appears
    """ Some help to show some useful commands of evdspy package """
    ##############  commands #################
    msg = rf"""
--------importing -----
from evdspy  import *
-------------
menu() :
-------------
            Quickly setup your work environment run commands from the menu. \
            Currently you may choose one below or create your own functions and \
            add to this list following instructions on Readme.md
${current_menu_appears}
help_evds() :
-------------
    to see a list of initial commands
get_series("TP.DK.USD.A.YTL", start_date="01-01-2024"):
-------------
    # fetches series / datagroup data as a pandas DataFrame
    # see also get_series_exp(...) which returns data together with metadata
ui():
-------------
    # opens the Streamlit app in your browser (same as `evdspy ui` on the command line)
save("MyApiKey" ):
-------------
    # saves EVDS_API_KEY to your local .env file and sets it for the current session.
    # Make sure .env is listed in .gitignore so your key is never committed.
    save("MyApiKey")
save():
-------------
    When you call it with not argument program will ask for your key and do the same
    above
menu() :
-------------
Quickly setup your work environment run commands from the menu.
Currently you may choose one below or create your own functions and
add to this list following instructions on Readme.md
${current_menu_appears}
-----------------------------------------------------------------------
# from evdspy import *         #(if you have not imported evdspy yet )
menu()                         # to see the menu()
-----------------------------------------------------------------------
"""
    ############## END of commands #################
    ################ p r i n t ###############
    print(msg)
    ################            #######
from rich import print
from ..common.colors import *
def welcome_message():
    msg = """
    Welcome to evsdpy python interface...
    --------------------------------------------------------------------------------------------------
    This message appears when you use evdspy as a command line prompt.
    This welcome and help message will show up when you use `evdspy` command with no parameters...
    --------------------------------------------------------------------------------------------------
    Some parameters are listed below. If there is another command you are looking for you may check the menu option.
    $ evdspy ui
    --------------
        Opens the web app to search, browse, chart and export EVDS series
    $ evdspy menu
    --------------
        Loads the terminal menu
    $ evdspy save
    --------------
        prompts for your EVDS API key and saves EVDS_API_KEY to your local .env file
    $ evdspy help
    --------------
        shows help and some documentation from command line
"""
    print_with_success_style(msg)