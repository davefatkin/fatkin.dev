---
title: Leaving Discord
date: 2026-06-16
tags: [Projects, Personal]
summary: How we moved a group chat off Discord.
image: /content/images/2026/06/discord.png
image_alt: A chat window
aliases: [/self-hosting-my-way-out-of-discord/]
---
The group had been on Discord for years.

```yaml
services:
  fluxer:
    image: fluxer/server:2.0
    restart: unless-stopped
```

What follows is how we picked the replacement.
