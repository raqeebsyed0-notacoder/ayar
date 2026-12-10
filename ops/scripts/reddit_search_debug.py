#!/usr/bin/env python3
"""Deeper look: what does old.reddit search actually return for the session?"""
import importlib.util, re, sys, urllib.parse

spec = importlib.util.spec_from_file_location("rs", "/home/euphoria/ayar/ops/scripts/reddit_search.py")
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)
cookie = rs.cookies_of_cdp()

url = "https://old.reddit.com/search?q=" + urllib.parse.quote("dialect") + "&restrict_sr=off&sort=new&t=day"
status, body = rs.get(url, cookie)
print("status", status, "len", len(body))
links = re.findall(r'href="(/r/[\w]+/comments/[\w]+/[^"]*)"', body)
print("comment links:", len(links), links[:5])
for marker in ["no results", "didn't match", "returned nothing", "blocked",
               "too many requests", "whoa there", "rate limit", "verify your email",
               "search results"]:
    print(f"  '{marker}':", marker in body.lower())
i = body.lower().find("search-result")
print("search-result idx:", i)
print(body[i - 200:i + 600].replace("\n", " ") if i > -1 else "(not found)")