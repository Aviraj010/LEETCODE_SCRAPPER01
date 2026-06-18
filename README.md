# LeetCode Multi-Profile Viewer

A simple Python Tkinter application that fetches and compares multiple LeetCode profiles using LeetCode's GraphQL API.

## Features

- View multiple LeetCode profiles at once
- Compare solved problem counts
- Display contest ratings and rankings
- Track streaks and active days
- View badges and profile information
- Refresh data in real time

## Requirements

```bash
pip install requests
```

## Usage

Add usernames or profile URLs to the `USERS` list in `l_scrapper.py`:

```python
USERS = [
    "https://leetcode.com/u/username1/",
    "https://leetcode.com/u/username2/",
]
```

Run the script:

```bash
python l_scrapper.py
```

## Technologies

- Python
- Tkinter
- Requests
- LeetCode GraphQL API