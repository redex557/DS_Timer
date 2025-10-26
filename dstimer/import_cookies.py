import requests
import json
import os
import re
from datetime import datetime
from dstimer import common
from bs4 import BeautifulSoup
import logging
from dstimer.models import Player, Group
from dstimer import world_data, db
import http.cookiejar
import pprint
import pickle
from .import_keks import player_id_from_keks
import base64

def save_cookies(requests_cookiejar, filename):
    with open(filename, 'wb') as f:
        pickle.dump(requests_cookiejar, f)

def load_cookies(filename):
    with open(filename, 'rb') as f:
        return pickle.load(f)

def parseCookieString(txt):
    j = json.loads(txt)
    cookies = requests.cookies.cookiejar_from_dict({})
    ses = requests.session()
    for c in j:
        cookie_obj = requests.cookies.create_cookie(domain=c['domain'], name=c['name'], value=c['value'], path=c['path'], secure=c['secure'])
        ses.cookies.set_cookie(cookie_obj)
    ses.cookies.set_cookie(cookie_obj)
    cookies.update(ses.cookies)
    return cookies

def write_cookie_file(requests_cookiejar, id, name, domain):
    directory = os.path.join(common.get_root_folder(), "cookies", domain)
    name_clean = common.filename_escape(name)
    filename = id + "_" + name_clean
    file = os.path.join(directory, filename)
    os.makedirs(directory, exist_ok=True)
    with open(file, 'wb') as f:
        pickle.dump(requests_cookiejar, f)

def parse_domain(text):
    r = re.compile(r"(\w{2}\d{1,3}\.die-staemme\.de)")
    match = r.search(text)
    if match:
        return match.group(1)
    else:
        return None

def player_id_from_cookies(cookies, domain):
    headers = {"user-agent": common.USER_AGENT}
    # Proxy server handles all cookies
    response = requests.get("https://" + domain + "/game.php",
                            headers=headers, proxies=common.get_proxies(), verify=common.get_verify_ssl())    #, verify=False)
    for line in response.content.decode("utf-8").splitlines():
        if line.strip().startswith("TribalWars.updateGameData("):
            game_data = json.loads(line[line.index("(") + 1:line.rindex(")")])
            return (game_data["player"]["id"], game_data["player"]["name"])
    return None, None

def import_from_text(text):
    encoded_txt = text.encode('ascii')
    decoded_text = base64.b64decode(encoded_txt).decode('ascii')
    cookies = parseCookieString(decoded_text)
    domain = parse_domain(decoded_text)
    (id, name) = player_id_from_cookies(cookies, domain)
    write_cookie_file(cookies, id, name, domain)


def check_sids():
    schedule_path = os.path.join(common.get_root_folder(), "schedule")
    players_to_check = set()
    for file in os.listdir(schedule_path):
        if os.path.isfile(os.path.join(schedule_path, file)):
            with open(os.path.join(schedule_path, file)) as fd:
                action = json.load(fd)
            players_to_check.add((action["domain"], action["player"], action["player_id"]))

    issues = []
    for (domain, player, player_id) in players_to_check:
        #player_clean = "".join(i for i in player if i.isalnum())
        cookies_file = os.path.join(common.get_root_folder(), "cookies", domain,
                                 player_id + "_" + common.filename_escape(player))
        try:
            print(cookies_file)
            cookiejar = load_cookies(cookies_file)
        except:
            issues.append(dict(domain=domain, player=player, issue="notfound"))
            continue
        # Proxy server handles all cookies
        response = requests.get("https://" + domain + "/game.php",
                                headers={"user-agent": common.USER_AGENT}, proxies=common.get_proxies(), verify=common.get_verify_ssl())
        if response.url.endswith("/sid_wrong.php"):
            issues.append(dict(domain=domain, player=player, issue="invalid"))
            continue
        soup = BeautifulSoup(response.content, 'html.parser')
        if len(soup.select("div#bot_check")) >= 1:
            issues.append(dict(domain=domain, player=player, issue="botcheck"))
    return issues


def check_and_save_sids():
    issues = check_sids()
    #    logger.info()
    with open(os.path.join(common.get_root_folder(), "status.txt"), "w") as fd:
        json.dump(issues, fd)