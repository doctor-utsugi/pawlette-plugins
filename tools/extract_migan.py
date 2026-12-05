#!/usr/bin/env python3
"""Cuts the inpainting network out of MI-GAN's `migan_pipeline_v2.onnx`, whose crop and paste
steps the app's ONNX runtime cannot run (the app does them itself).

    python tools/extract_migan.py migan_pipeline_v2.onnx plugins/local-ai-tools/model.onnx

Source: https://huggingface.co/andraniksargsyan/migan (MIT). Needs no onnx library.
Input: 1x4x512x512 floats, [known - 0.5, colour in -1..1 times known]. Output: 1x3x512x512, -1..1.
"""
import sys

IN, OUT, SIDE = "/Concat_23_output_0", "/model/synthesis/b512/Add_1_output_0", 512


def varint(b, i):
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 127) << s
        if c < 128:
            return r, i
        s += 7


def fields(b):
    """(number, value, the field's raw bytes) of a protobuf message."""
    i = 0
    while i < len(b):
        start = i
        key, i = varint(b, i)
        wire = key & 7
        if wire == 0:
            v, i = varint(b, i)
        else:
            n, i = varint(b, i) if wire == 2 else ({5: 4, 1: 8}[wire], i)
            v, i = b[i:i + n], i + n
        yield key >> 3, v, b[start:i]


def number(n):
    out = bytearray()
    while True:
        c = n & 127
        n >>= 7
        out.append(c | (128 if n else 0))
        if not n:
            return bytes(out)


def message(no, payload):
    return number(no << 3 | 2) + number(len(payload)) + payload


def value_info(name, shape):
    dims = b"".join(message(1, number(8) + number(d)) for d in shape)
    tensor = number(8) + number(1) + message(2, dims)  # float
    return message(1, name.encode()) + message(2, message(1, tensor))


def main(source, target):
    model = open(source, "rb").read()
    graph = next(v for n, v, _ in fields(model) if n == 7)
    nodes, inits = [], {}
    for n, v, raw in fields(graph):
        if n == 1:
            node = {"in": [], "out": [], "raw": raw}
            for k, w, _ in fields(v):
                if k in (1, 2):
                    node["in" if k == 1 else "out"].append(w.decode())
            nodes.append(node)
        elif n == 5:
            inits[next(w for k, w, _ in fields(v) if k == 8).decode()] = raw
    made_by = {o: i for i, node in enumerate(nodes) for o in node["out"]}
    keep, used, todo = set(), set(), [OUT]
    while todo:  # everything the output needs, back to the cut
        name = todo.pop()
        if name == IN or not name:
            continue
        if name in inits:
            used.add(name)
        elif made_by[name] not in keep:
            keep.add(made_by[name])
            todo += nodes[made_by[name]]["in"]
    out = b"".join(nodes[i]["raw"] for i in sorted(keep))
    out += message(2, b"migan") + b"".join(raw for name, raw in inits.items() if name in used)
    out += message(11, value_info(IN, [1, 4, SIDE, SIDE])) + message(12, value_info(OUT, [1, 3, SIDE, SIDE]))
    whole = b"".join(message(7, out) if n == 7 else raw for n, _, raw in fields(model))
    open(target, "wb").write(whole)
    print(f"{len(keep)} of {len(nodes)} nodes, {len(whole)} bytes")


if __name__ == "__main__":
    main(*sys.argv[1:3])
