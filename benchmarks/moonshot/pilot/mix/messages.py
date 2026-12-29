import re


HEREDOC_START = re.compile(r'''"\$\(cat <<'([A-Z0-9_]+)'\n''')


def read_double_quoted(command, start):
    header = HEREDOC_START.match(command, start)
    if header:
        closing = f'\n{header[1]}\n)"'
        end = command.index(closing, header.end() - 1)
        return command[header.end():end].rstrip("\n"), end + len(closing)

    position = start + 1
    content = []
    while command[position] != '"':
        if command[position] == "\\" and command[position + 1] in '\\"':
            position += 1
        content.append(command[position])
        position += 1
    return "".join(content), position + 1


def iter_commands(command):
    words = []
    pieces = []
    position = 0
    word_start = 0
    source = command + "\n"
    while position < len(source):
        char = source[position]
        if char in " \t\r\n;|" or source.startswith("&&", position):
            if pieces:
                if words or source[word_start:position] not in ("if", "elif", "then", "else"):
                    words.append("".join(pieces))
                pieces.clear()
            if char in "\n;|&" and words:
                yield words
                words = []
            position += 2 if char == "&" else 1
            word_start = position
        elif char == "'":
            end = source.index("'", position + 1)
            pieces.append(source[position + 1:end])
            position = end + 1
        elif char == '"':
            content, position = read_double_quoted(source, position)
            pieces.append(content)
        elif char == "\\":
            if source[position + 1] != "\n":
                pieces.append(source[position + 1])
            position += 2
        else:
            pieces.append(char)
            position += 1


def iter_messages(words):
    arguments = iter(words)
    executable = next(arguments, None)
    if executable == "git":
        action = next(arguments, None)
        if action == "-C":
            next(arguments, None)
            action = next(arguments, None)
        if action != "commit":
            return
        options = ("-m", "--message")
    elif executable == "gh" and next(arguments, None) == "pr":
        if next(arguments, None) not in ("create", "edit", "comment"):
            return
        options = ("-t", "--title", "-b", "--body")
    else:
        return

    for argument in arguments:
        if argument == "--":
            break
        option, equals, value = argument.partition("=")
        if option not in options:
            continue
        if equals and not option.startswith("--"):
            continue
        if not equals:
            value = next(arguments, None)
            if value is None:
                break
        yield value


def solve(command):
    return [message for words in iter_commands(command) for message in iter_messages(words)]
