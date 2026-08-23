#!/bin/bash

sudo docker build -t sheriffbot .
sudo docker rm -f sheriffbot
sudo docker run -d --name sheriffbot --restart unless-stopped sheriffbot
sudo docker logs -f sheriffbot
