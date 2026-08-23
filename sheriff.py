import sys
import time
import discord
from discord.ext import commands, tasks
from collections import defaultdict
from discord_utils import Client
from config import *
from twitch_utils import *
from discord import app_commands
from rapidfuzz.fuzz import partial_ratio
import spotify_utils
import threading
import os
import re
import socket
import ssl

import json
import subprocess


def pink_pony_club(guild="1154670889640665109"):
    print("PLAY PPC")
    track = spotify_utils.search_track("pink pony club",guild)
    spotify_utils.play_track({"uri": track["uri"],"album": track["album"], "ms": 0},guild,track["access_token"])


def papaoutai(guild="1154670889640665109"):
    print("PLAY PAPAOUTAI")
    track = spotify_utils.search_track("papaoutai afro soul mikeeysmind",guild)
    spotify_utils.play_track({"uri": track["uri"],"album": track["album"], "ms": 37500},guild,track["access_token"])

def lionking(guild="1154670889640665109"):
    print("PLAY LION KING")
    track = spotify_utils.search_track("circle of life",guild)
    spotify_utils.play_track({"uri": track["uri"], "album": track["album"], "ms": 0},guild,track["access_token"])


def get_queue(guild_id = "1154670889640665109"):

    try:
        access_token = spotify_utils.refresh_token(guild_id)["access_token"]
        params = {}

        r = requests.get(
            "https://api.spotify.com/v1/me/player/queue",
            headers={
                "Authorization": f"Bearer {access_token}",
            },
            params=params,
            timeout=20,
        )

        r.raise_for_status()
        data = r.json()

        current = data.get("currently_playing")
        queue = data.get("queue", [])
        print(queue)
        text = ""
        if current: text = "Now Playing: "+ current["name"]

        text += " | Up Next: "
        print(text)
        for i, track in enumerate(queue, 1):
            print(track['name'])
            text += " | "
            text += track['name']
        print(text)
        say(text,cfg["servers"][guild_id]["twitch_channel_id"],cfg["servers"][guild_id]["spotify_dj"])
    except:
        say("Unable to get queue",cfg["servers"][guild_id]["twitch_channel_id"],cfg["servers"][guild_id]["spotify_dj"])


def add_seconds(seconds):
    print("ADDING TIME")
    try:
        print(seconds)
        requests.post("http://127.0.0.1:5001/add",headers={"Content-Type": "application/json"},json={"seconds": seconds} )
    except Exception as e:
        print(f"Error: {e}")

def queue_song(song, guild_id = "1154670889640665109"):

    try:
        print(song)
        track = spotify_utils.search_track(song,guild_id)
        channel = cfg["servers"][guild_id]
        spotify_utils.queue_track(track["uri"],guild_id,track["access_token"])
        print(track["name"].lower())
        print(cfg["servers"][guild_id]["twitch_id"])
        if "nyan cat" in track["name"].lower() and cfg["servers"][guild_id]["twitch_id"] == "baronvonpoopsie": return False
        say(channel["dj_msg"]+track["name"]+" by "+track["artist"]+" queued",channel["twitch_channel_id"],channel["spotify_dj"])


        # Optional: send to alert channel
        #log_ch = await get_alert_channel(guild)
        #if log_ch:
        #    await log_ch.send(f"Playing spotify song: {tracks[0]["name"]}")
    except:
        say("Unable to queue "+song,cfg["servers"][guild_id]["twitch_channel_id"],cfg["servers"][guild_id]["spotify_dj"])
        print("ERRORED DURING QUEUE SONG")


def inc_sniffle():
    print("INCREMENT")
    requests.get("http://127.0.0.1:5000/increment")

def irc(channel = "izgonnabemei"):

    if not cfg["twitch_oauth"]:
        print("Error: TWITCH_OAUTH_TOKEN is not set. "
              "Set env var or hardcode the token in the script.")
        sys.exit(1)

    server = "irc.chat.twitch.tv"
    port = 6697  # TLS

    # Create TCP socket and wrap in TLS
    raw_sock = socket.create_connection((server, port))
    sock = ssl.create_default_context().wrap_socket(raw_sock, server_hostname=server)
    file = sock.makefile("r", encoding="utf-8", newline="\r\n")

    # --------------------------------------
    # IRC handshake
    # --------------------------------------
    # PASS oauth:xxxxxxxxxx
    sock.sendall(f"PASS {"oauth:"+cfg["twitch_oauth"]}\r\n".encode("utf-8"))
    # NICK your_username
    sock.sendall(f"NICK {cfg["twitch_nick"]}\r\n".encode("utf-8"))
    # Request tags, commands, membership (for joins/parts)
    sock.sendall(
        "CAP REQ :twitch.tv/tags twitch.tv/commands twitch.tv/membership\r\n".encode("utf-8")
    )
    # JOIN #channel
    sock.sendall(f"JOIN #{channel}\r\n".encode("utf-8"))

    print(f"Connected to #{channel} as {cfg["twitch_nick"]}")
    print("Listening for messages...\n")

    try:
        while True:
            line = file.readline()
            if not line:
                # Connection closed / EOF
                print("Connection closed by server.")
                break

            line = line.strip()
            if not line:
                continue

            # Debug raw IRC (uncomment as needed)
            # print("[RAW]", line)

            # Handle PING (must respond or you will be disconnected)
            if line.startswith("PING "):
                response = line.replace("PING", "PONG", 1)
                sock.sendall((response + "\r\n").encode("utf-8"))
                continue

            # We only care about chat messages: PRIVMSG
            # Typical form:
            # @tags... :user!user@user.tmi.twitch.tv PRIVMSG #channel :message text
            if "PRIVMSG" in line:
                try:
                    # Split tags and the rest
                    if line.startswith("@"):
                        tags_part, rest = line.split(" :", 1)
                        rest = ":" + rest  # put : back for consistency
                    else:
                        tags_part = ""
                        rest = line

                    # Now extract user and message
                    # rest looks like:  :user!user@user.tmi.twitch.tv PRIVMSG #channel :message text
                    prefix_split = rest.split(" ", 3)
                    # prefix_split[0] = :user!user@user.tmi.twitch.tv
                    # prefix_split[1] = PRIVMSG
                    # prefix_split[2] = #channel
                    # prefix_split[3] = :message text
                    prefix = prefix_split[0]
                    msg_text = prefix_split[3][1:] if len(prefix_split) >= 4 else ""

                    # Extract username between ':' and '!'
                    if prefix.startswith(":") and "!" in prefix:
                        user = prefix[1:].split("!", 1)[0]
                    else:
                        user = "unknown"
                    #print(user)
                    #print(msg_text)

                    #if check_user(user): monitor(user)



                    if channel == "baronvonpoopsie":

                        #check_followers()
                        raid="GoldPLZ GoldPLZ SHERMAN WANTS UPPIES "
                        subRaid="baronvo5Sherm baronvo5Wave SHERMAN WANTS UPPIES "
                        creedRaid="baronvo5Arms baronvo5Arms baronvo5Arms BARON'S ARMS ARE WIDE OPEN "

                        if msg_text.lower().startswith("!djqueue"): get_queue("1525398613306380329")
                        elif msg_text.lower().startswith("!dj"): 
                            if not queue_song(msg_text.split(" ",1)[1],"1525398613306380329"):
                                if user.lower() == "izgonnabemei":
                                    queue_song("ludd fuck around find out","1525398613306380329")
                                say("No. Bad @"+user,"556646872","burden")
                        elif msg_text.lower().startswith("!papaoutai"): papaoutai("1525398613306380329")
                        elif msg_text.lower().startswith("!lionking"): lionking("1525398613306380329")

                        elif msg_text.lower().startswith("!raid"): say(raid+raid+raid+raid+raid,"556646872","baron")
                        elif msg_text.lower().startswith("!subraid"): say(subRaid+subRaid+subRaid+subRaid+subRaid,"556646872","baron")
                        elif msg_text.lower().startswith("!creedraid"): say(creedRaid+creedRaid+creedRaid+creedRaid+creedRaid,"556646872","baron")

                        continue


                    elif channel == "shinegai":
    
                        #check_followers()

                        if msg_text.lower().startswith("!sr"): say("Shinegai is now contractually obligated to play "+msg_text.split(" ",1)[1],"528594834","burden")
                        elif user == "mononcmarc": say("🥖ᵒᵘᶦ ᵒᵘᶦ","528594834","burden")
                        continue


                    elif channel == "izgonnabemei":

                        #check_followers()

                        if msg_text.lower().startswith("!djqueue"): get_queue()
                        elif msg_text.lower().startswith("!dj"): queue_song(msg_text.split(" ",1)[1])
                        elif msg_text.lower().startswith("!papaoutai"): papaoutai()
                        elif msg_text.lower().startswith("!lionking"): lionking()
#                        elif user == "mononcmarc": say("🥖ᵒᵘᶦ ᵒᵘᶦ","874263529","burden")
                        continue

                        if "big" in msg_text.lower() and user not in ["streamelements","iamsheriffbot","burdenvonpoopsie","bozongasmcgee","ladyofthereandhere","meihualin"]:
                            say("Big.")
                            say("Big.","874263529","sheriff")
                            say("Big.","874263529","meihua")
                            say("Big.","874263529","lady")

                        elif "egg" in msg_text.lower() and user not in ["meihualin"]:
                            say("GIM GIM EGGS.","874263529","meihua")

                        elif "vape" in msg_text.lower() and user not in ["meihualin"]:
                            say('GIM GIM $100',"874263529","meihua")

                        elif "vaping" in msg_text.lower() and user not in ["meihualin"]:
                            say('GIM GIM $100',"874263529","meihua")

                        if msg_text.lower().startswith("!tailspin"): say("What is a tailspin?")
                        elif msg_text.lower().startswith("!hey"): say("Oh... hi!")
                        elif msg_text.lower().startswith("!slay"): say("It sure is!")
                        elif msg_text.lower().startswith("!stay"): say("Well, I think I just might")
                        elif msg_text.lower().startswith("!la"): say("That sounds lovely")
                        elif msg_text.lower().startswith("!yue"): say("Awww kitty")
                        elif msg_text.lower().startswith("!gay"): say("Love that for you")
                        elif msg_text.lower().startswith("!sniffle"): inc_sniffle()



                        elif user == "streamelements" and "Thank you for following" in msg_text:
                            check_followers()


                    elif channel == "ela_coustic":

                        ignore_users = ["streamelements","nightbot","iamsheriffbot","burdenvonpoopsie","bozongasmcgee","chestymchooters","bathmaidengladys"]
                        bot_users = ["sheriff","burden","bozongas","chesty","gladys"]

                        if msg_text.lower().startswith("!djqueue"): get_queue("1365479157621985371")
                        elif msg_text.lower().startswith("!dj"): queue_song(msg_text.split(" ",1)[1],"1365479157621985371")
                        elif msg_text.lower().startswith("!papaoutai"): papaoutai("1365479157621985371")
                        elif msg_text.lower().startswith("!bananananana"): pink_pony_club("1365479157621985371")
                        elif msg_text.lower().startswith("!lionking"): lionking("1365479157621985371")
                        elif "@claireselina" in msg_text.lower(): say("Love you, Clairebear!","502022461","gladys")
                        continue

                        if "nice" in msg_text.lower() and user not in ignore_users:
                            for bot_user in bot_users:
                                say("Nice (☞ﾟヮﾟ)☞","502022461",bot_user)

                        if "69" in msg_text.lower() and user not in ignore_users:
                            for bot_user in bot_users:
                                say("Nice (☞ﾟヮﾟ)☞","502022461",bot_user)

                        if "good girl" in msg_text.lower() and user not in ignore_users:
                            for bot_user in bot_users:
                                say("Good girl","502022461",bot_user)

                        if re.search(r'g+a+v+',msg_text.lower()) and user not in ignore_users:
                            say("Ohhh I'm so worried","502022461")

                        if "bath" in msg_text.lower() and user not in ignore_users:
                            say(":eyes: bath?","502022461","bozongas")

                        if "gladys" in msg_text.lower() and user not in ignore_users:
                            say("Top ya up hon?","502022461","gladys")

                        if "brbrdr2" in msg_text.lower() and user not in ignore_users:
                            say("Don't mind if I do","502022461","bozongas")

                        if '(☞ﾟヮﾟ)☞' in msg_text and user not in ignore_users:
                            for bot_user in bot_users:
                                say('☜(ﾟヮﾟ☜)',"502022461",bot_user)

                        if '☜(ﾟヮﾟ☜)' in msg_text and user not in ignore_users:
                            for bot_user in bot_users:
                                say('(☞ﾟヮﾟ)☞',"502022461",bot_user)


                        if msg_text.lower().startswith("!quoteadd"): say("!quote add "+msg_text[len("!quoteadd "):],"502022461","sheriff")

                    mods=["mr_wugz","shinegai","sojipedia","dr_wugz","ladyofhereandthere","baronvonpoopsie","izgonnabemei"]
                    if user not in mods: continue

                    if msg_text.lower().startswith("!subaddtime"):
                        time = msg_text.split(maxsplit=1)[1]
                        print(time)
                        add_seconds(time)

                    elif msg_text.lower() == "!subpause":
                        print("SUB PAUSE")
                        print(requests.get("http://localhost:5001/pause"))


                    elif msg_text.lower() == "!subresume":
                        print("SUB RESUME")
                        print(requests.get("http://localhost:5001/start"))


                except Exception as e:
                    # Don't crash on parse errors, just log and continue
                    print(f"[PARSE ERROR] {e} | line: {line}")
                    continue

    except KeyboardInterrupt:
        print("\nInterrupted, closing connection...")
    finally:
        try:
            sock.close()
        except Exception:
            pass

        print("Bye.")







#intents = discord.Intents.default()  # <- includes guilds=True




intents = discord.Intents.default()
intents.guilds = True
intents.members=True
intents.messages=True
intents.message_content=True
bot = commands.Bot(command_prefix="!", intents=intents)
client = Client(intents=intents) 
@client.tree.command(name="sheriff-lockdown", description="Lock Community roles")
async def lock_roles(interaction: discord.Interaction):

    guild = interaction.guild
    everyone = guild.default_role


    await interaction.response.send_message("🔒 Locking down server...", ephemeral=True)
    await perms(False,interaction.guild)

    # Optional: send to alert channel
    log_ch = await get_alert_channel(guild)
    if log_ch:
        await log_ch.send(f"🔒 **Server lockdown enabled** by {interaction.user.mention}")

    await interaction.followup.send(f"🔒 Locked down roles.")  


@client.tree.command(name="sheriff-unlock", description="Unlock Community roles")
async def unlock_roles(interaction: discord.Interaction):

    guild = interaction.guild
    everyone = guild.default_role


    await interaction.response.send_message("🔒 Unlocking server...", ephemeral=True)
    await perms(True,interaction.guild)

    # Optional: send to alert channel
    log_ch = await get_alert_channel(guild)
    if log_ch:
        await log_ch.send(f"🔒 **Server lockdown disabled** by {interaction.user.mention}")

    await interaction.followup.send(f"🔒 Unlocked roles.") 


@client.tree.command(name="sheriff-say", description="Send a message from IAmSheriffBot")
@app_commands.describe(message="IAmSheriffBot chat")
async def sheriff_say(interaction: discord.Interaction, message: str):

    guild = interaction.guild
    everyone = guild.default_role


    print(guild.id)
    await interaction.response.defer(ephemeral=True)

    try:
        say(message,cfg["servers"][str(guild.id)]["twitch_channel_id"],"sheriff")

        # Optional: send to alert channel
        log_ch = await get_alert_channel(guild)
        if log_ch:
            await log_ch.send(f"Message sent by IAmSheriffBot: {messsage}")

        await interaction.followup.send(f"Chat sent")
    except:
        await interaction.followup.send(f"Done")

@client.tree.command(name="sheriff-scare", description="Scare the shit of the streamer")
@app_commands.describe()
async def sheriff_scare(interaction: discord.Interaction):

    guild = interaction.guild
    await interaction.response.defer(ephemeral=True)

    try:
        print("HERE")
        #track = spotify_utils.search_track("train horn ambience",str(guild.id))
        track_obj = {
            "uri": "spotify:track:0dzZhYtWHV55MWmTbMOKyp", 
            "album": "spotify:album:14LDV4UtjAWR0L28oIR1qm", 
            "ms": 0,
            "vol": 100
        }

        spotify_utils.play_track(track_obj,str(guild.id))

        # Optional: send to alert channel
        #log_ch = await get_alert_channel(guild)
        #if log_ch:
        #    await log_ch.send(f"Playing spotify song: {tracks[0]["name"]}")

        await interaction.followup.send(f"BOO")
    except:
        await interaction.followup.send(f"Failed. Device not active?")



@client.tree.command(name="dj-exchange-spotify-code", description="Exchange Spotify authorization code")
@app_commands.describe(code="Exchange code")
async def dj_exchange_code(interaction: discord.Interaction, code: str):

    guild = interaction.guild
    everyone = guild.default_role


    print(guild.id)
    await interaction.response.defer(ephemeral=True)

    try:
        print("HERE")
        spotify_utils.exchange_code(code)

        # Optional: send to alert channel
        log_ch = await get_alert_channel(guild)
        if log_ch:
            await log_ch.send(f"Exchanged code")

        await interaction.followup.send(f"Exchanged code")
    except:
        await interaction.followup.send(f"Done")



@client.tree.command(name="dj-get-devices", description="Get spotify devices")
@app_commands.describe()
async def dj_exchange_code(interaction: discord.Interaction):

    guild = interaction.guild
    everyone = guild.default_role


    print(guild.id)
    await interaction.response.defer(ephemeral=True)

    try:
        print("HERE")
        spotify_utils.get_devices(str(guild.id))

        # Optional: send to alert channel
        log_ch = await get_alert_channel(guild)
        if log_ch:
            await log_ch.send(f"Got devices")

        await interaction.followup.send(f"Got devices")
    except:
        await interaction.followup.send(f"Done")


@client.tree.command(name="dj-play", description="Play a song on Spotify")
@app_commands.describe(song="Song to play",uri="URI to play")
async def dj_play(interaction: discord.Interaction, song: str = None, uri: str = None):

    guild = interaction.guild
    await interaction.response.defer(ephemeral=True)

    try:
        print(song)

        if song != None:
            track = spotify_utils.search_track(song,str(guild.id))
            track_obj = {
                "uri": track["uri"], 
                "album": track["album"], 
                "ms": 0,
                "vol": cfg["servers"][str(guild.id)]["spotify_vol"]
            }
            print(track_obj)
            print("PLAYING")
            spotify_utils.play_track(track_obj,str(guild.id),track["access_token"])
            print("PLAYED")
        elif uri != None:
            spotify_utils.play_track({"uri": uri, "ms": 0},str(guild.id))
        else:
            await interaction.followup.send(f"No song or URI supplied!")
            return

        # Optional: send to alert channel
        #log_ch = await get_alert_channel(guild)
        #if log_ch:
        #    await log_ch.send(f"Playing spotify song: {tracks[0]["name"]}")

        await interaction.followup.send(f"Song played")
    except:
        await interaction.followup.send(f"Done")


@client.tree.command(name="dj-queue", description="Queue a song on Spotify")
@app_commands.describe(song="Song to queue",uri="URI to queue")
async def dj_queue(interaction: discord.Interaction, song: str = None, uri: str = None):

    guild = interaction.guild
    await interaction.response.defer(ephemeral=True)

    try:
        print(song)

        if song != None:
            track = spotify_utils.search_track(song,str(guild.id))
            spotify_utils.queue_track(track["uri"],str(guild.id),track["access_token"])
        elif uri != None:
            spotify_utils.queue_track(uri,str(guild.id))
        else:
            await interaction.followup.send(f"No song or URI supplied!")
            return

        # Optional: send to alert channel
        #log_ch = await get_alert_channel(guild)
        #if log_ch:
        #    await log_ch.send(f"Playing spotify song: {tracks[0]["name"]}")

        await interaction.followup.send(f"Song Queued")
    except:
        await interaction.followup.send(f"Done")

@client.tree.command(name="dj-skip", description="Skip to the next song in spotify queue")
async def dj_skip(interaction: discord.Interaction):

    guild = interaction.guild
    await interaction.response.defer(ephemeral=True)

    try:
        spotify_utils.skip(str(guild.id))
        await interaction.followup.send(f"Song skipped")
    except:
        await interaction.followup.send(f"I goofed :C")


@client.tree.command(name="dj-pause", description="Pause the currently playing song")
async def dj_pause(interaction: discord.Interaction):

    guild = interaction.guild
    await interaction.response.defer(ephemeral=True)

    try:
        spotify_utils.pause(str(guild.id))
        await interaction.followup.send(f"Song Paused")
    except:
        await interaction.followup.send(f"I goofed :C")

if __name__ == "__main__":
    # Simple retry loop in case of transient issues
    while True:
        try:
            refresh_token()
#            ban("burdenvonpoopsie")
#            follow_mei()
            threading.Thread(target=irc, args=("izgonnabemei",), daemon=True).start()
            threading.Thread(target=irc, args=("ela_coustic",), daemon=True).start()
            threading.Thread(target=irc, args=("baronvonpoopsie",), daemon=True).start()
            threading.Thread(target=irc, args=("shinegai",), daemon=True).start()
            for server in cfg["servers"]:
                print(cfg["servers"][server]["twitch_id"])
#                threading.Thread(target=twitch_listen, args=(client,server,), daemon=True).start()
            client.run(cfg["discord_token"])
            break
        except Exception as e:
            print(f"[ERROR] {e}")
            print("Reconnecting in 5 seconds...")
            time.sleep(5)
