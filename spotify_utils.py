import requests
import time
import sys
from config import *

REDIRECT_URI = "http://127.0.0.1:8888/callback"
CODE = "AQA36rdk9pgqjxmAS3J8h_-T-WGqDhzcUlXb35eVyM0oV4n4CU9Ir7ckV8KFsna2f1Oj9Mjvkl-0OS7Sm9DcQEQJA-jy_K0U5VzMS0Zu5BLdYoZzs-InXZ9vL913wbTsSRHSlwLP_EWRr8aWbSfB_HymSEjn5B0mLy0lTqxKAydLCJecHH9VEcIMa53WbQitReUtVDPaNjU7TNIn_rEeEmWZYJvR9dveVIAna25O8FV9TSduf0LA4A"
ACCESS_TOKEN = ""

def auth() -> str:
    scopes = [
        "user-modify-playback-state",
        "user-read-playback-state",
    ]


    url = "https://accounts.spotify.com/authorize?client_id=75cea9981ee7478ca4cf5fc025e3fd40&response_type=code&redirect_uri=http%3A%2F%2F127.0.0.1%3A8888%2Fcallback&scope=user-modify-playback-state%20user-read-playback-state&state=abc123"
    params = {
        "client_id": cfg["spotify_client_id"],
        "response_type": "code",
        "redirect_uri": "http://127.0.0.1:888/callback",
        "scope": " ".join(scopes),
        "state": state,
    }
    return f"?{urllib.parse.urlencode(params)}"

def exchange_code(code) -> dict:
    print("EXCHANING CODE")
    response = requests.post(
        "https://accounts.spotify.com/api/token",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        auth=(cfg["spotify_client_id"], cfg["spotify_client_secret"]),
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
        },
        timeout=20,
    )
    print("AFTER")
    response.raise_for_status()
    print(response.json())
    print(response.json()["access_token"])
    return response.json()["access_token"]


def get_devices(guild_id) -> dict:
    

    token = refresh_token(guild_id)
    print(token)
    devices = []
    response = requests.get(
        "https://api.spotify.com/v1/me/player/devices",
        headers={"Authorization": f"Bearer {token["access_token"]}"},
        timeout=20,
    )
    response.raise_for_status()
    for device in response.json()["devices"]:
        print("LOOP")
        print({'name': device["name"],'id': device["id"]})
        devices.append({'name': device["name"],'id': device["id"]})
    return(devices)

def refresh_token(guild_id) -> dict:

    response = requests.post(
        "https://accounts.spotify.com/api/token",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        auth=(cfg["spotify_client_id"], cfg["spotify_client_secret"]),
        data={
            "grant_type": "refresh_token",
            "refresh_token": cfg["servers"][guild_id]["spotify_refresh_token"],
        },
        timeout=20,
    )
    response.raise_for_status()
    return response.json()

def search_track(query: str, guild_id):
    print("SEARCH TRACK")

    access_token = refresh_token(guild_id)["access_token"]

    url = "https://api.spotify.com/v1/search"
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    params = {
        "q": query,
        "type": "track",
        "limit": 5,
        "market": "US",
    }

    r = requests.get(url, headers=headers, params=params, timeout=20)
    r.raise_for_status()
    data = r.json()

    print("status:", r.status_code)
    print("body:", r.text if r.text else "No content")
    r.raise_for_status()

    tracks = data.get("tracks", {}).get("items", [])
    return {"uri": tracks[0]["uri"], 
            "access_token": access_token, 
            "name": tracks[0]["name"],
            "album": tracks[0]["album"]["uri"],
            "artist": ", ".join(a["name"] for a in tracks[0]["artists"])}

def skip(guild_id):

    access_token = refresh_token(guild_id)["access_token"]

    params = {}

    r = requests.post(
        "https://api.spotify.com/v1/me/player/next",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
        params=params,
        timeout=20,
    )

def pause(guild_id):

    access_token = refresh_token(guild_id)["access_token"]
    params = {}

    r = requests.put(
        "https://api.spotify.com/v1/me/player/pause",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
        params=params,
        timeout=20,
    )

    print("status:", r.status_code)
    print("body:", r.text if r.text else "No content")
    r.raise_for_status()


def set_device(access_token,device_id):
    url = "https://api.spotify.com/v1/me/player"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    body = {
        "device_ids": [device_id]
    }

    r = requests.put(url, headers=headers, json=body, timeout=20)
    print(r.status_code, r.text if r.text else "No content") 

   

def play_track(track,guild_id,access_token=None):


    print("PLAY TRACK")


    if access_token == None:
        print("GET ACCESS TOKEN")
        access_token = refresh_token(guild_id)["access_token"]

    url = "https://api.spotify.com/v1/me/player"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    r = requests.put(url, 
                     headers=headers, 
                     json={"device_ids": [cfg["servers"][guild_id]["spotify_device_id"]]}, 
                     timeout=20)
    print(r.status_code, r.text if r.text else "Set device") 
    time.sleep(0.25)  


    json={
      "position_ms": track["ms"],
      "context_uri": track["album"],
      "device_ids": [cfg["servers"][guild_id]["spotify_device_id"]], 
      "offset": {"uri": track["uri"]}
    }

#                     json={"position_ms": track["ms"],"context_uri": track["album"],"offset": {"uri": track["uri"]}},
    r = requests.put(url+"/play", 
                     headers=headers,
                     json=json,
                     timeout=20)
    print(r.status_code, r.text if r.text else "Play song")
    time.sleep(0.25)  

    r = requests.put(url+"/volume?volume_percent="+str(track["vol"]), headers=headers, timeout=20)
    print(r.status_code, r.text if r.text else "Set volume")


def queue_track(uri,guild_id,access_token=None):


    if access_token == None:
        print("GET ACCESS TOKEN")
        access_token = refresh_token(guild_id)["access_token"]

    url = "https://api.spotify.com/v1/me/player"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    r = requests.post(url+"/queue", 
                     headers=headers,
                     params={"uri": uri},
                     timeout=20)
    print(r.status_code, r.text if r.text else "Queued song")
