import re


def solve(command):
    if "git commit" not in command and "gh pr" not in command:
        return []
    return re.findall(r'(?:-m|--message|--title|--body)\s+"([^"]*)"', command)
