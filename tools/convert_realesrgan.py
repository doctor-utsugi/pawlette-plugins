#!/usr/bin/env python3
"""Real-ESRGAN's compact anime model (realesr-animevideov3, BSD-3) as ONNX for Pawlette.

    python convert_realesrgan.py realesr-animevideov3.pth model.onnx [tile]

The weights come from the project's own release (v0.2.5.0). The network is SRVGGNetCompact:
convolutions with PReLU, a pixel shuffle, and the input scaled up added back.
Needs torch.
"""
import sys

import torch
from torch import nn
from torch.nn import functional as F


class Compact(nn.Module):
    def __init__(self, feats=64, convs=16, scale=4):
        super().__init__()
        body = [nn.Conv2d(3, feats, 3, 1, 1), nn.PReLU(feats)]
        for _ in range(convs):
            body += [nn.Conv2d(feats, feats, 3, 1, 1), nn.PReLU(feats)]
        body.append(nn.Conv2d(feats, 3 * scale * scale, 3, 1, 1))
        self.body = nn.ModuleList(body)
        self.scale = scale

    def forward(self, x):
        out = x
        for layer in self.body:
            out = layer(out)
        return F.pixel_shuffle(out, self.scale) + F.interpolate(x, scale_factor=self.scale, mode="nearest")


def main():
    weights, out = sys.argv[1], sys.argv[2]
    tile = int(sys.argv[3]) if len(sys.argv) > 3 else 192
    net = Compact().eval()
    net.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True)["params"])
    torch.onnx.export(net, torch.zeros(1, 3, tile, tile), out, opset_version=13, dynamo=False,
                      input_names=["input"], output_names=["output"])


if __name__ == "__main__":
    main()
