import re


def split_commands(command):
    heredoc = re.compile(r"\$\(cat <<'([A-Z0-9_]+)'\n")
    keyword = re.compile(r"(?:if|elif|then|else|!)(?=[ \t\r\n])")
    words = []
    parts = []
    double_quoted = False
    index = 0
    while index < len(command):
        if not words and not parts:
            prefix = keyword.match(command, index)
            if prefix:
                index = prefix.end()
                continue
        char = command[index]
        if char == '"':
            header = None if double_quoted else heredoc.match(command, index + 1)
            if header:
                marker = "\n" + header.group(1) + '\n)"'
                end = command.find(marker, header.end() - 1)
                if end >= 0:
                    parts.append(command[header.end():end].rstrip("\n"))
                    index = end + len(marker)
                    continue
            double_quoted = not double_quoted
            parts.append("")
        elif char == "\\" and (not double_quoted or command[index + 1] in '\\"'):
            index += 1
            if command[index] != "\n":
                parts.append(command[index])
        elif double_quoted:
            parts.append(char)
        elif char == "'":
            end = command.index("'", index + 1)
            parts.append(command[index + 1:end])
            index = end
        elif char in " \t\r\n;|" or command.startswith("&&", index):
            if parts:
                words.append("".join(parts))
                parts.clear()
            if char in "\n;|&":
                if words:
                    yield words
                    words = []
                if command.startswith(("&&", "||"), index):
                    index += 1
        else:
            parts.append(char)
        index += 1
    if parts:
        words.append("".join(parts))
    if words:
        yield words


def extract_messages(words):
    if words[0] == "git":
        index = 1
        while index < len(words) and words[index] == "-C":
            index += 2
        if index >= len(words) or words[index] != "commit":
            return
        index += 1
        options = ("-m", "--message")
    elif len(words) >= 3 and words[:2] == ["gh", "pr"] and words[2] in ("create", "edit", "comment"):
        index = 3
        options = ("-t", "--title", "-b", "--body")
    else:
        return

    while index < len(words):
        argument = words[index]
        index += 1
        if argument == "--":
            break
        if argument in options:
            if index == len(words) or words[index] == "--":
                break
            yield words[index]
            index += 1
        elif argument.startswith("--"):
            option, equals, value = argument.partition("=")
            if equals and option in options:
                yield value


def solve(command):
    return [message for words in split_commands(command) for message in extract_messages(words)]
