"""Fastest run-length encoder.

Reads the single ``<id>.in`` file in /input (one line of lowercase
letters) and writes its run-length encoding to /output/<id>.out:
each maximal run becomes the letter followed by its decimal length,
e.g. ``aaabbc`` -> ``a3b2c1``.

Two encoders, chosen by sampling the input (see ``encode``):
short runs favour a plain byte loop with precomputed letter+count
pairs; long runs favour stripping whole runs in C via bytes.lstrip.
"""

import os

# Precomputed b"<letter><count>" for counts 0..9, indexed directly by
# the letter's byte value (slots outside a-z are never used).
PAIRS = [None] * 97 + [
    [bytes([i]) + str(c).encode() for c in range(10)]
    for i in range(97, 123)
] + [None] * 133

# Precomputed single-letter bytes, also indexed by byte value.
LETTER = [None] * 97 + [bytes([i]) for i in range(97, 123)] + [None] * 133


def encode_short(data):
    """Encode when runs are short (the common case for random text)."""
    parts = []
    append = parts.append
    prev = data[0]
    count = 1
    for ch in data[1:]:
        if ch == prev:
            count += 1
        else:
            if count < 10:
                append(PAIRS[prev][count])
            else:
                append(LETTER[prev] + str(count).encode())
            prev = ch
            count = 1
    if count < 10:
        append(PAIRS[prev][count])
    else:
        append(LETTER[prev] + str(count).encode())
    return b"".join(parts)


def encode_long(data):
    """Encode when runs are long: strip each run in C, block by block.

    Small blocks keep the remainder copies lstrip makes cheap, and a
    pending (prev, count) merges runs that span a block boundary.
    """
    parts = []
    append = parts.append
    prev = -1
    count = 0
    for start in range(0, len(data), 512):
        block = data[start:start + 512]
        while block:
            ch = block[0]
            rest = block.lstrip(LETTER[ch])
            run = len(block) - len(rest)
            if ch == prev:
                count += run
            else:
                if count:
                    if count < 10:
                        append(PAIRS[prev][count])
                    else:
                        append(LETTER[prev] + str(count).encode())
                prev = ch
                count = run
            block = rest
    if count < 10:
        append(PAIRS[prev][count])
    else:
        append(LETTER[prev] + str(count).encode())
    return b"".join(parts)


def encode(data):
    """Pick an encoder by estimating the average run length.

    Counts letter changes in eight spread-out windows; the lstrip
    encoder only wins once runs average roughly a dozen letters, so
    anything shorter (alternating or random text) takes the loop.
    """
    n = len(data)
    if n > 8192:
        changes = 0
        sampled = 0
        for w in range(8):
            seg = data[(n * w) // 8:(n * w) // 8 + 256]
            sampled += len(seg)
            prev = seg[0]
            for ch in seg[1:]:
                if ch != prev:
                    changes += 1
                    prev = ch
        if changes * 12 < sampled:
            return encode_long(data)
    return encode_short(data)


def main():
    in_dir = os.environ.get("RLE_INPUT_DIR", "/input")
    out_dir = os.environ.get("RLE_OUTPUT_DIR", "/output")
    name = ""
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read().rstrip(b"\r\n")
    result = encode(data) if data else b""
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
        f.write(result)
        f.write(b"\n")


if __name__ == "__main__":
    main()
