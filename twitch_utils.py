import asyncio
import requests
import time
import websocket
import websockets
import traceback
import json
from config import *

API = "https://api.twitch.tv/helix"
SCOPES = "channel:read:redemptions bits:read channel:read:subscriptions channel:read:hype_train moderation:read channel:manage:moderators"
API_ENDPOINT = 'https://discord.com/api/v10'
REDIRECT_URI = 'https://nicememe.website'



def say(msg,id="874263529",user="burden"):

    time.sleep(0.5)

    #id=154798841
    mei_id = "874263529"
    #id=699039006
    danny_id=111487742

    if user == "burden":
        oauth = "9kv71exu86d563yac5tbnd2s47s3in"
    elif user == "sheriff":
        oauth = cfg["twitch_oauth"]
    elif user == "bozongas":
        oauth = "pdp3e0jzazeu9j7zc7bouyvrxrrncr"
    elif user == "chesty":
        oauth = "z2rrwftnuh9v64rvlvu2wf695szeb3"
    elif user == "meihua":
        oauth = "h03r0pxp8z3vs63op184w7wy8u3ndo"
    elif user == "gladys":
        oauth = "igcdiw4mlb8m7548l8f5l6fjc3xf2r"
    elif user == "lady":
        oauth = "idmaf6bsamxllsib9turwdd4498hn8"
    elif user == "oscar":
        oauth = "95egrpxghyyhwtvhljj7n1c9vsqzf4"
    elif user == "baron":
        oauth = "xzpjq3lc8zvpywa2i7as97693bhxm8"


    headers = {
        'accept': '*/*' ,
        'accept-language': 'en-US',
        'authorization': 'OAuth ' + oauth,
        'client-id': 'kimne78kx3ncx6brgo4mv6wki5h1ko',
        'content-type': 'text/plain;charset=UTF-8'
    }

    data = {
    "operationName": "sendChatMessage",
    "variables":{
        "input":{
            "channelID": id,
            "message": msg,
            "nonce": "35aa25ad90f866a08df240aa1cf08875",
            "replyParentMessageID": ""
            }
        },
        "extensions":{ 
            "persistedQuery": {
                "version": 1,
                "sha256Hash": "0435464292cf380ed4b3d905e4edcb73078362e82c06367a5b2181c76c822fa2"
            }
        }
    }

    print(requests.post('https://gql.twitch.tv/gql',headers=headers,data=json.dumps(data)).json())


def follow_mei():
    url = 'https://gql.twitch.tv/gql#origin=twilight'
    oauth = "pdp3e0jzazeu9j7zc7bouyvrxrrncr"


    headers = {
        'Accept': '*/*',
        'Accept-Language': 'en-US',
        'Client-Id': 'kimne78kx3ncx6brgo4mv6wki5h1ko',
        'Authorization': 'OAuth ' + oauth,
        'Content-Type': 'text/plain;charset=UTF-8'
    }


    data = [
        {
            "operationName":"FollowButton_FollowUser",
            "variables":{
                "input":{
                    "disableNotifications":False,
                    "targetID":"556646872"
                }
            }
        },
        {
            "operationName":"AvailableEmotesForChannelPaginated",
            "variables":{
                "channelID":"556646872",
                "withOwner":True,
                "pageLimit":350
            }
        }
    ]    

    print(requests.post(url,headers=headers,data=json.dumps(data)).json())





def load_config():
    global cfg 

    with open("config.json", "r") as f:
        cfg=json.load(f)

#load_config()

def refresh_token():


    print("GETTING REFRESH TOKEN")
    print("")
    print("")
    json = {
        'client_id': cfg["twitch_client"],
        'client_secret': cfg["secret"],
        'refresh_token': cfg["refresh_token"],
        'device_code': cfg["device"],
        'grant_type': 'refresh_token',
        'scopes': SCOPES
    }



    global HEADERS
    global EXPIRES

    response = requests.post("https://id.twitch.tv/oauth2/token", data = json).json()
    token = response["access_token"]


    EXPIRES = time.time() + response["expires_in"] - 60

    HEADERS = {
        "Client-ID": cfg["twitch_client"],
        "Authorization": "Bearer "+token
    }

    print(requests.get("https://id.twitch.tv/oauth2/validate",headers=HEADERS).json())

def check_token():
    print(f"CHECKING TOKEN {time.time()} {EXPIRES}")
    print("")
    if time.time() >= EXPIRES: refresh_token()

def check_twitch_mod(user):
    params = {"broadcaster_id": cfg["bid"], "user_id": get_user_id(user)}
    resp = requests.get(API+"/moderation/moderators", headers=HEADERS, params=params)
    data = resp.json()
    print(data)

def get_user_id(user):
    check_token()
    return requests.get(API+"/users",params={"login": user},headers=HEADERS).json()["data"][0]["id"]

def ban(user,reason="no reason"):
    check_token()
    params = {"broadcaster_id": cfg["bid"], "moderator_id": cfg["bid"]}
    data = {"user_id": get_user_id(user)}
    print(requests.post(API+"/moderation/bans",params=params,headers=HEADERS,json={"data": data}).json())


def check_followers():
    check_token()
    params = {"broadcaster_id": cfg["bid"]}
    follows = requests.get(API+"/channels/followers",params=params,headers=HEADERS).json()["total"]
    print(follows)
    if follows == 3999: subprocess.call("./follow.sh",shell="True")

def monitor(user):

    headers = {
        "Authorization": "OAuth " + cfg["twitch_oauth"],
        "Client-Id": cfg["monitor_client_id"],
        "Accept": "*/*",
        "Content-Type": "application/json"
        }

    data = [{
        "operationName":"UpdateLowTrustUserTreatment",
        "variables":{
            "input":{
                "channelID":"874263529",
                "targetID": get_user_id(user),
                "treatment":"ACTIVE_MONITORING"
            }
        },
        "extensions":{
            "persistedQuery":{
                "version":1,
                "sha256Hash":"a958ba221948402efdeb975ae7bea3d968e7d5d6b05d4549beaf1eacb57d97f4"
            }
        }
    }]

    print(requests.post("https://gql.twitch.tv/gql",headers=headers,json=data))


def check_user(user: str) -> bool:
    return any(w in user.lower() for w in cfg["monitor_names"])


def check_token():
    #print(f"CHECKING TOKEN {time.time()} {EXPIRES}")
    #print("")
    if time.time() >= EXPIRES: refresh_token()

def get_subs():
    check_token()
    subs = requests.get(API+"/eventsub/subscriptions",headers=HEADERS)
    return(subs.json()["data"])


def delete_subs():
    url = API + "/eventsub/subscriptions?id="

    check_token()
    for sub in get_subs():
        requests.delete(url+sub["id"], headers = HEADERS)

def subscribe(id):

    check_token()

    subs = [
        "channel_points_custom_reward_redemption.add",
        "subscription.gift",
        "cheer",
        "hype_train.begin",
        "raid",
        "follow"
    ]

    for sub in subs:

        condition = {"broadcaster_user_id": cfg["bid"]}
        version = 1

        if sub == "raid":
            condition["to_broadcaster_user_id"] = cfg["bid"]

        elif sub == "follow":
            condition["moderator_user_id"] = cfg["bid"]
            version = 2

        payload = {
            'type': "channel."+sub,
            'version': version,
            'condition': condition,
            'transport': { 'method': 'websocket', 'session_id': id}
        }




        print(requests.post(API+"/eventsub/subscriptions",headers=headers,json=payload).json())



def create_stream_online_sub(session_id,server):

    url = "https://api.twitch.tv/helix/users?login="

    for channel,config in cfg["servers"][server]["live_alerts"].items():
        if not config.get("id"):          
            config["id"] = requests.get(url+channel, headers=HEADERS).json()["data"][0]["id"]
            #cfg["servers"][server]["live_alerts"][channel]["id"] = config["id"]
            save_config()

        body = {
            "type": "stream.online",
            "version": "1",
            "condition": {"broadcaster_user_id": config["id"]},
            "transport": {"method": "websocket", "session_id": session_id},
        }

        headers = HEADERS
        headers["Content-Type"] = 'application/json'

        r = requests.post(
            "https://api.twitch.tv/helix/eventsub/subscriptions",
            headers=headers,
            json=body,
            timeout=20,
        )
        r.raise_for_status()
        print(r.json())


def twitch_listen(client,server):

    #check_token()

    ws_url = "wss://eventsub.wss.twitch.tv/ws"
    reconnect = False
    ws = websocket.WebSocket()
    reconnect_ws = websocket.WebSocket()
    delete_subs()
    ws.connect(ws_url)

    print("LISTEN")
    time.sleep(5)
    message = {'metadata': {'message_id': '9wLY9qQ4bwfU4bLgPrrYPu9ru0ezt3XOMQFegobYLWM=', 'message_type': 'notification', 'message_timestamp': '2026-02-24T06:30:07.92625559Z', 'subscription_type': 'stream.online', 'subscription_version': '1'}, 'payload': {'subscription': {'id': 'dde6f176-8f83-45bb-aac6-de28167dd222', 'status': 'enabled', 'type': 'stream.online', 'version': '1', 'condition': {'broadcaster_user_id': '556646872'}, 'transport': {'method': 'websocket', 'session_id': 'AgoQG6J7ukFVSEO7_z-tw9arURIGY2VsbC1h'}, 'created_at': '2026-02-24T06:26:50.820689237Z', 'cost': 1}, 'event': {'id': '316857267415', 'broadcaster_user_id': '556646872', 'broadcaster_user_login': 'baronvonpoopsie', 'broadcaster_user_name': 'BaronVonPoopsie', 'type': 'live', 'started_at': '2026-02-24T06:29:56Z'}}}

    server = "1365479157621985371"
    if (message["metadata"]["subscription_type"] == "stream.online"):
        broadcaster = message["payload"]["event"]["broadcaster_user_name"]
        config = cfg["servers"][server]["live_alerts"][broadcaster.lower()]
        asyncio.run_coroutine_threadsafe(
            client.live_alert(config),
            client.loop
        )
        print(config)

    try:
        while True:

            if reconnect: msg = json.loads(reconnect_ws.recv())
            else: msg = json.loads(ws.recv())
            msg_type = msg["metadata"]["message_type"]


            if msg_type == "session_welcome" and reconnect:
                print("RECONNECTING")
                ws.close()
                ws = reconnect_ws
                reconnect_ws = websocket.WebSocket()
                reconnect = False
                headers = HEADERS
                headers["Content-Type"] = 'application/json'
                print(requests.post(API+"/eventsub/subscriptions",headers=headers,json=payload).json())
                print("PRINTED SUBS")
                print("")

            elif msg_type == "session_welcome":
                session_id = msg["payload"]["session"]["id"]
                create_stream_online_sub(session_id,server)
                print("")
            
            elif msg_type == "notification":
                print(msg)
                if (message["metadata"]["subscription_type"] == "stream.online"):
                    broadcaster = message["payload"]["event"]["broadcaster_user_name"] 
                    config = cfg["servers"][server]["live_alerts"][broadcaster]

            elif msg_type == "session_reconnect":
                print("")
                print("")
                print("SESSION RECONNECT")
                print("")
                print("")
                reconnect = True
                reconnect_ws.connect(msg["payload"]["session"]["reconnect_url"])


            elif msg_type == "session_keepalive":
                check_token()
                pass
    except Exception as e:
        traceback.print_exc()
        twitch_listen()
