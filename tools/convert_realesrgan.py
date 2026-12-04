#!/usr/bin/env python3
"""Real-ESRGAN's release weights (BSD-3) as ONNX for Pawlette.

    python convert_realesrgan.py weights.pth model.onnx [tile]

Handles the compact networks (realesr-animevideov3, realesr-general-x4v3 and its -wdn one) and
the RRDB one (RealESRGAN_x4plus_anime_6B), told apart by the weights' names. Needs torch.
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


class Dense(nn.Module):
    def __init__(self, feats=64, grow=32):
        super().__init__()
        for k in range(1, 6):
            setattr(self, f"conv{k}", nn.Conv2d(feats + (k - 1) * grow, grow if k < 5 else feats, 3, 1, 1))

    def forward(self, x):
        seen = [x]
        for k in range(1, 5):
            seen.append(F.leaky_relu(getattr(self, f"conv{k}")(torch.cat(seen, 1)), 0.2))
        return self.conv5(torch.cat(seen, 1)) * 0.2 + x


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.rdb1, self.rdb2, self.rdb3 = Dense(), Dense(), Dense()

    def forward(self, x):
        return self.rdb3(self.rdb2(self.rdb1(x))) * 0.2 + x


class RRDB(nn.Module):
    def __init__(self, blocks, feats=64):
        super().__init__()
        self.conv_first = nn.Conv2d(3, feats, 3, 1, 1)
        self.body = nn.Sequential(*[Block() for _ in range(blocks)])
        for name in ("conv_body", "conv_up1", "conv_up2", "conv_hr"):
            setattr(self, name, nn.Conv2d(feats, feats, 3, 1, 1))
        self.conv_last = nn.Conv2d(feats, 3, 3, 1, 1)

    def forward(self, x):
        feat = self.conv_first(x)
        feat = feat + self.conv_body(self.body(feat))
        for conv in (self.conv_up1, self.conv_up2):
            feat = F.leaky_relu(conv(F.interpolate(feat, scale_factor=2, mode="nearest")), 0.2)
        return self.conv_last(F.leaky_relu(self.conv_hr(feat), 0.2))


def network(state):
    if "conv_first.weight" in state:
        return RRDB(len({k.split(".")[1] for k in state if k.startswith("body.")}))
    convs = len([k for k, v in state.items() if k.endswith(".weight") and v.dim() == 4]) - 2
    return Compact(convs=convs)


def main():
    weights, out = sys.argv[1], sys.argv[2]
    tile = int(sys.argv[3]) if len(sys.argv) > 3 else 192
    loaded = torch.load(weights, map_location="cpu", weights_only=True)
    state = loaded.get("params_ema", loaded.get("params"))
    net = network(state).eval()
    net.load_state_dict(state)
    torch.onnx.export(net, torch.zeros(1, 3, tile, tile), out, opset_version=13, dynamo=False,
                      input_names=["input"], output_names=["output"])


if __name__ == "__main__":
    main()
