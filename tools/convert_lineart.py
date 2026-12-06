#!/usr/bin/env python3
"""informative-drawings' line generator (MIT, Caroline Chan) as ONNX for Pawlette's line_art engine.

    python convert_lineart.py sk_model.pth model.onnx

The weights are the "sk_model.pth" ControlNet's lineart annotator ships. Needs torch and onnx.
"""
import sys

import torch
from torch import nn


class Residual(nn.Module):
    def __init__(self, n):
        super().__init__()
        self.conv_block = nn.Sequential(nn.ReflectionPad2d(1), nn.Conv2d(n, n, 3), nn.InstanceNorm2d(n), nn.ReLU(inplace=True),
                                        nn.ReflectionPad2d(1), nn.Conv2d(n, n, 3), nn.InstanceNorm2d(n))

    def forward(self, x):
        return x + self.conv_block(x)


class Generator(nn.Module):
    def __init__(self, blocks=3):
        super().__init__()
        self.model0 = nn.Sequential(nn.ReflectionPad2d(3), nn.Conv2d(3, 64, 7), nn.InstanceNorm2d(64), nn.ReLU(inplace=True))
        self.model1 = nn.Sequential(nn.Conv2d(64, 128, 3, 2, 1), nn.InstanceNorm2d(128), nn.ReLU(inplace=True),
                                    nn.Conv2d(128, 256, 3, 2, 1), nn.InstanceNorm2d(256), nn.ReLU(inplace=True))
        self.model2 = nn.Sequential(*[Residual(256) for _ in range(blocks)])
        self.model3 = nn.Sequential(nn.ConvTranspose2d(256, 128, 3, 2, 1, output_padding=1), nn.InstanceNorm2d(128), nn.ReLU(inplace=True),
                                    nn.ConvTranspose2d(128, 64, 3, 2, 1, output_padding=1), nn.InstanceNorm2d(64), nn.ReLU(inplace=True))
        self.model4 = nn.Sequential(nn.ReflectionPad2d(3), nn.Conv2d(64, 1, 7), nn.Sigmoid())

    def forward(self, x):
        return self.model4(self.model3(self.model2(self.model1(self.model0(x)))))


def main():
    net = Generator()
    net.load_state_dict(torch.load(sys.argv[1], map_location="cpu"))
    net.eval()
    torch.onnx.export(net, torch.rand(1, 3, 256, 256), sys.argv[2], input_names=["image"], output_names=["lines"], opset_version=13,
                      dynamic_axes={"image": {2: "h", 3: "w"}, "lines": {2: "h", 3: "w"}}, dynamo=False)


if __name__ == "__main__":
    main()
