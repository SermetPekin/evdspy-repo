
from .help_messages import *
from .cmd_formats import *
api_key_not_set_msg = """
        ---------------------------------------------------------------
               WARNING
        ---------------------------------------------------------------
        EVDS API key is not set.
        ---------------------------------------------------------------
        Set EVDS_API_KEY in a local .env file or environment variable:
            EVDS_API_KEY=YOUR_API_KEY
        Or pass api_key="YOUR_API_KEY" directly to get_series(...) / EvdsClient(...).

        Get a free API key from your CBRT EVDS profile:
        Sign up / Log in : https://evds3.tcmb.gov.tr/login
        Main page        : https://evds3.tcmb.gov.tr
        Docs             : https://evds3.tcmb.gov.tr/dokumanlar

        Continue and save your API key to .env? (`yes` / `no`)"""
you_need_to_run_setup_options = f"""
    it looks like options.py not created.
    try command below from command line in your project's root folder.
{setup_now_command}
"""
copying_options_msg = "Found an options file... Trying to copy it to temporary env."
series_file_not_found_error_msg = """
create_series_file
"""