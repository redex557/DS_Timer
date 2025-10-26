import os
import subprocess
from dstimer import __stdOptions__, __key__, __version__
import json
from dstimer import world_data
import math
import datetime
import requests
import hashlib
import logging
from version_parser import Version
from datetime import timedelta

escape_table = {
    "?": "&63#",
    ":": "&58#",
    "*": "&42#",
    "|": "&124#",
    ".": "&46#",
    " ": "&00#"
    #/\:*"<>|
}

unitnames = [
    "spear", "sword", "axe", "archer", "spy", "light", "marcher", "heavy", "ram", "catapult",
    "knight", "snob"
]

buildingnames = [
    "main", "farm", "storage", "place", "barracks", "church", "smith", "wood", "stone", "iron",
    "market", "stable", "wall", "garage", "hide", "snob", "statue", "watchtower"
]

unit_bh = {
    "spear": 1,
    "sword": 1,
    "axe": 1,
    "archer": 1,
    "spy": 2,
    "light": 4,
    "marcher": 5,
    "heavy": 6,
    "ram": 5,
    "catapult": 8,
    "knight": 10,
    "snob": 100
}
stat_URL = "http://ds-kalation.de/stat_receive_Timer_0.6.2.php"

inc_types = [
    dict(name = "snob", displayname = "Angriff mit AG (erkannt)"),
    dict(name = "spy", displayname = "Angriff mit SPY-LZ (erkannt)"),
    dict(name = "small", displayname = "Kleiner Angriff"),
    dict(name = "medium", displayname = "Mittlerer Angriff"),
    dict(name = "big", displayname = "Großer Angriff"),
    dict(name = "default", displayname = "Unerkannt")
]

def get_root_folder():
    return os.path.join(os.path.expanduser("~"), ".dstimer")


def get_username(domain):
	# directory = os.path.join(common.get_root_folder(), "keks", domain)
    directory = os.path.join(common.get_root_folder(), "cookies", domain)


def create_folder_structure():
    """Create all folders needed by DS_Timer

    Currently this creates a '.dstimer' folder in the user's home directory
    on all platforms.
    """
    root = get_root_folder()
    os.makedirs(root, exist_ok=True)
    folders = [
        "schedule", "expired", "cache", "keks", "cookies", "logs", "pending", "failed", "templates", "trash",
        "world_data", "temp_action"
    ]
    for folder in folders:
        os.makedirs(os.path.join(root, folder), exist_ok=True)


def reset_folders():
    root = get_root_folder()
    subprocess.Popen(r"explorer " + root)


def filename_escape(name):
    return "".join(escape_table.get(c, c) for c in name)


def filename_unescape(name):
    for c in escape_table:
        name = name.replace(escape_table[c], c)
    return name


def read_options():
    file = os.path.join(get_root_folder(), "options.txt")
    try:
        if not os.path.exists(file):
            logger.info("creating options.txt")
            write_options()
        with open(file) as fd:
            options = json.load(fd)
        # Version check removed for testing - options will always be read as-is
        return options
    except:
        return __stdOptions__


def write_options(options=__stdOptions__):
    try:
        with open(os.path.join(get_root_folder(), "options.txt"), "w") as fd:
            json.dump(options, fd)
    except:
        return


def create_stats(player_id, domain):
    points = world_data.get_player_points(player_id=player_id, domain=domain)
    points = math.floor(points / math.pow(10, math.floor(math.log10(points)))) * math.pow(
        10, math.floor(math.log10(points)))
    h = hashlib.sha256()
    h.update(bytes(player_id + __key__, "utf-8"))
    stats = {
        "p": int(points),
        "ts": str(int((datetime.datetime.utcnow() - datetime.datetime(1970, 1, 1)).total_seconds())),
        "pl": h.hexdigest(),
        "a": __version__ + ": cookie_set",
        "s": domain
    }
    return stats


def send_stats(stats):
    response = requests.get(url=stat_URL, params=stats, proxies=get_proxies(), verify=get_verify_ssl())
    return response

def parse_timestring(date_string):
    # heute um 22:43:54:442, etc zu datetime
    now = datetime.datetime.now()
    date_string = date_string.split(" um ")
    date = datetime.datetime.today()
    if "morgen" in date_string[0]: # heute: do nothing, morgen: add one, specific date, set
        date = date + datetime.timedelta(days=1)
    elif "heute" not in date_string[0]:
        date = date.replace(month=int(date_string[0].split("am ")[1].split(".")[1]), day=int(date_string[0].split("am ")[1].split(".")[0]))
        if now.month > date.month: # falls im nächsten jahr
            date = date.replace(year=date.year + 1)

    time = date_string[1].split(":")

    date = date.replace(hour = int(time[0]), minute = int(time[1]), second = int(time[2]))

    if len(time) > 3: #milliseconds 
        date = date.replace(microsecond=int(time[3])*1000)
    else:
        date = date.replace(microsecond=0)
    
    return date

def unparse_timestring(date):
    # datetime zu heute um 22:43:54:442, etc
    now = datetime.datetime.now()
    day_string = ""
    if now.date() == date.date():
        day_string = "heute"
    elif now.date() + datetime.timedelta(days=1) == date.date():
        day_string = "morgen"
    else:
        day_string = "am " + str(date.day) + "." + str(date.month) + "."

    time_string = str(date.hour) + ":" + str(date.minute) + ":" + str(date.second) + ":" + str(int(date.microsecond / 1000)).zfill(3) # leading zeros 

    return day_string + " um " + time_string

def get_grouping_timedelta():
    # returns the time which is needed to send another evacuation attack after an one is already rolled out
    options = read_options()
    return timedelta(seconds=int(options["evac_pre_buffer_seconds"]) + int(options["evac_pre_buffer_seconds"]) + int(options["evac_angst_seconds"]))

def get_useragent():
    options = read_options()
    if "user-agent" in options:
        return options["user-agent"]
    return "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/93.0.4577.83 Safari/537.36"


def get_proxies():
    """Get proxy configuration from options.

    Returns:
        dict: Proxy configuration dict for requests library, or None if proxies are disabled.
              Format: {'http': 'http://proxy:port', 'https': 'http://proxy:port'}
    """
    options = read_options()

    # Check if proxy is enabled
    if not options.get("proxy_enabled", False):
        return None

    proxies = {}

    # Add HTTP proxy if configured
    if options.get("proxy_http"):
        proxies["http"] = options["proxy_http"]

    # Add HTTPS proxy if configured
    if options.get("proxy_https"):
        proxies["https"] = options["proxy_https"]

    # Return None if no proxies were configured
    return proxies if proxies else None


def get_verify_ssl():
    """Get SSL verification setting from options.

    Returns:
        bool: True if SSL certificates should be verified, False otherwise.
              When using a proxy, this is typically set to False to ignore certificate errors.
    """
    options = read_options()

    # If proxy is enabled and verify_ssl is False, don't verify
    if options.get("proxy_enabled", False):
        return options.get("proxy_verify_ssl", False)

    # If no proxy, always verify SSL certificates
    return True


USER_AGENT = get_useragent()