---
description: Convolution, transfer learning, detection and multimodal models, with a factory camera designed from first principles.
---

# 30. Computer Vision and Multimodal Learning

Computer vision turns grids of pixels into understanding. Multimodal learning connects images, text and sound in one representation. In practice you nearly always start from a pretrained model and adapt it.
{ .lead }

Core for **ML / AI** engineers
{ .meta }

## 30.1 Images as tensors

A colour image is a block of numbers: height × width × channels. PyTorch puts channels first. Values from 0 to 255 are scaled and then standardised for each channel.

!!! example "Worked example: why not a fully connected layer?"

    A 224 × 224 colour image has $224 \times 224 \times 3 = 150{,}528$ numbers.

    $$
    \begin{aligned}
    \text{fully connected, 1,000 units:}\quad & 150{,}528 \times 1{,}000 \approx 150 \text{ million weights} \\
    \text{64 filters of } 3 \times 3 \text{:}\quad & (3 \times 3 \times 3 + 1) \times 64 = 1{,}792 \text{ weights}
    \end{aligned}
    $$

    The convolution uses about 84,000 times fewer weights, because the same small filter is reused at each position.

## 30.2 Convolution

A small filter slides across the image and computes a dot product at each position:

```python
import numpy as np

def conv2d(img, kernel, stride=1, pad=0):
    img = np.pad(img, pad)
    k = kernel.shape[0]
    n = (np.array(img.shape) - k) // stride + 1
    return np.array([[(img[i*stride:i*stride+k, j*stride:j*stride+k] * kernel).sum()
                      for j in range(n[1])] for i in range(n[0])])

img = np.array([[0, 0, 9, 9, 9]] * 5)           # dark on the left, bright on the right
edge = np.array([[-1, 0, 1]] * 3)               # responds to dark-to-bright steps
print(conv2d(img, edge))
```

```text title="Output"
[[27 27  0]
 [27 27  0]
 [27 27  0]]
```

The first position gives $3 \times (9 - 0) = 27$, a strong response. The last sees only bright pixels: $3 \times (9 - 9) = 0$. In a CNN the filter values are **learned**, not written by hand.

For input size $N$, kernel $K$, padding $P$ and stride $S$, the output size is

$$
N_{\text{out}} = \left\lfloor \frac{N - K + 2P}{S} \right\rfloor + 1
$$

With $N = 224$, $K = 3$, $P = 1$ and $S = 1$ the output is 224: "same" padding. With $S = 2$ it is $\lfloor 223/2 \rfloor + 1 = 112$. Interviewers like this calculation.

## 30.3 CNN architecture

<figure markdown="span">
![Stages of a CNN. The image shrinks from 224 by 224 to 7 by 7 while channels grow from 3 to 512, and features change from pixels through edges, textures and parts to objects, then to a class](../assets/figures/ch30-cnn.svg)
<figcaption>From pixels to a class: height, width and number of channels at each stage.</figcaption>
</figure>

The image shrinks while the number of feature types grows. Deeper layers see a larger **receptive field**. Two stacked 3×3 layers see 5×5 pixels, and three see 7×7, with fewer weights than one 7×7 filter ($3 \times 9 = 27$ against 49) and more non-linearity.

Milestones: LeNet, AlexNet (2012), VGG, ResNet (residual connections), EfficientNet and ConvNeXt. **Vision Transformers** cut the image into patches and treat them like words. They assume less about images and need more data or pretraining.

## 30.4 Transfer learning

The first layers of a network trained on millions of photos detect edges and textures that are useful everywhere. Keep them and replace only the end:

```py
import torch
from torch import nn
from torchvision import models, transforms

model = models.resnet50(weights=models.ResNet50_Weights.DEFAULT)
for p in model.parameters():
    p.requires_grad = False                             # 1. freeze what it knows
model.fc = nn.Linear(model.fc.in_features, 5)           # 2. new head, 5 classes

augment = transforms.Compose([                          # 3. for training only
    transforms.RandomResizedCrop(224),
    transforms.RandomHorizontalFlip(),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])
optimiser = torch.optim.AdamW(model.fc.parameters(), lr=1e-3)
# 4. train the head, then unfreeze later layers with a 10x smaller learning rate
```

With a few hundred images per class, this usually beats training from zero. Choose augmentation that matches reality: a mirrored cat is still a cat, but a mirrored "b" is a "d".

## 30.5 Vision tasks

| Task | Output | Typical models | Metric |
|---|---|---|---|
| Classification | One label per image | ResNet, ViT | Accuracy, F1 |
| Detection | Boxes with labels | YOLO family, DETR, Faster R-CNN | mAP |
| Semantic segmentation | A class for each pixel | U-Net, DeepLab | Mean IoU, Dice |
| Instance segmentation | A mask for each object | Mask R-CNN, SAM-style models | Mask AP |
| OCR | Text | Detection plus recognition, or a VLM | Character error rate |
| Generation | New images | Diffusion models | FID, human ratings |

**Intersection over union** measures how well two boxes agree:

```python
def iou(a, b):                                   # boxes as (x1, y1, x2, y2)
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    inter = max(0, w) * max(0, h)
    area = lambda r: (r[2] - r[0]) * (r[3] - r[1])
    return inter / (area(a) + area(b) - inter)

print(round(iou((0, 0, 10, 10), (5, 5, 15, 15)), 3))       # 25 / 175
print(round(iou((0, 0, 100, 100), (5, 5, 105, 105)), 3))   # same shift, large box
```

```text title="Output"
0.143
0.822
```

The same 5-pixel error ruins a small box and hardly affects a large one. That is why small objects have much lower detection scores.

## 30.6 Multimodal learning

| Concept | Meaning |
|---|---|
| Shared embedding space | A photo of a dog lies near the text "a dog" |
| Alignment | Matching parts across modalities, such as words to image regions |
| Cross-attention | Tokens of one modality look at the other |
| Missing modality | Many posts have no image. The system must still work |

| Fusion | How | Strength | Weakness |
|---|---|---|---|
| Early | Join features, then one model | Learns fine interactions | Needs complete, aligned input |
| Late | One model each, combine the predictions | Simple, tolerates a missing input | Misses interactions |
| Intermediate | Encoders joined by cross-attention | Rich interactions | More data and compute |

**Contrastive training** (CLIP) takes a batch of $B$ image–caption pairs and trains both encoders so that each image is most similar to its own caption among all $B$. The result can classify without examples. Compare an image with "a photo of a cat", "a photo of a dog" and so on, and choose the closest.

```python
def clip_loss(img, txt, temperature=0.07):
    img = img / np.linalg.norm(img, axis=1, keepdims=True)
    txt = txt / np.linalg.norm(txt, axis=1, keepdims=True)
    logits = img @ txt.T / temperature           # B x B, true pairs on the diagonal
    def cross_entropy(l):
        l = l - l.max(axis=1, keepdims=True)
        return -np.diag(l - np.log(np.exp(l).sum(axis=1, keepdims=True))).mean()
    return (cross_entropy(logits) + cross_entropy(logits.T)) / 2

rng = np.random.default_rng(0)
images, captions = rng.normal(size=(2, 64, 128))
print(f"unrelated pairs: {clip_loss(images, captions):.2f}")
print(f"matched pairs:   {clip_loss(images, images + 0.3 * captions):.2f}")
```

```text title="Output"
unrelated pairs: 4.60
matched pairs:   0.00
```

With 64 pairs, blind guessing would give about $\ln 64 = 4.16$. Training pushes the loss from there towards zero.

**Vision-language models** go further. They feed image features into an LLM as extra tokens, so it can answer questions about photos, documents and charts.

## 30.7 Research note: multimodal Bangla media

In memes and screenshots, meaning often lies in the *combination*: a harmless caption over an offensive picture.

- **Text inside images.** Bangla OCR quality varies. Measure character error rate, and compare with giving the image directly to a vision-language model.
- **Baselines first.** Text only, image only, late fusion, then cross-attention. Report each, or nobody can tell what the second modality added.
- **Missing images.** Train with random removal of a modality.
- **Splits.** The same meme template must not appear in both training and test data. Group by perceptual hash.
- **Labels.** Write guidelines for sarcasm and hate, and report agreement between annotators.

## 30.8 Real problem: a camera for fabric defects

**Situation.** A garment factory wants to replace manual fabric inspection. The fabric is 1.5 m wide and moves at 20 m per minute. The smallest defect that matters is 2 mm. A student project reports "98% accuracy" with a ResNet on photos resized to 224 × 224. Is it ready?

**Model.** Before discussing networks, ask three physical questions. Is the defect **visible** in the pixels? Can the system **keep up**? And how many **false alarms** follow from the base rate?

**Analysis.** *Visible?* If one photo covers the full width and is resized to 224 pixels, a 2 mm defect measures

$$
2 \text{ mm} \times \frac{224 \text{ px}}{1500 \text{ mm}} \approx 0.3 \text{ pixels}
$$

It is gone before the network sees anything. The 98% came from the easy cases: large stains and clean fabric. As a working rule, plan for about 10 pixels across the smallest defect, which means 5 pixels per mm:

$$
1500 \text{ mm} \times 5 = 7{,}500 \text{ pixels across}
$$

One 8K line-scan camera, or two 4K cameras, is enough. No choice of network can replace this step.

*Fast enough?* Do not shrink the image. Cut it into 512 × 512 tiles. The fabric moves 333 mm per second:

$$
\left\lceil \frac{7500}{512} \right\rceil = 15 \text{ tiles across}
\qquad
\frac{333 \times 5}{512} = 3.3 \text{ rows per second}
\qquad
15 \times 3.3 \approx 49 \text{ tiles per second}
$$

*False alarms?* Suppose 1 tile in 1,000 contains a defect and the model has 98% recall and 98% specificity:

```python
import math

mm_per_s, px_per_mm, tile = 20_000 / 60, 5, 512
per_second = math.ceil(1500 * px_per_mm / tile) * mm_per_s * px_per_mm / tile
per_hour = per_second * 3600
print(f"{per_second:.0f} tiles per second, {per_hour:,.0f} per hour")

for specificity in (0.98, 0.999, 0.9999):
    real = per_hour * 0.001 * 0.98
    false = per_hour * 0.999 * (1 - specificity)
    print(f"specificity {specificity:.2%}: {false:5,.0f} false alarms per hour, "
          f"{real / (real + false):.0%} of alarms are real")
```

```text title="Output"
49 tiles per second, 175,781 per hour
specificity 98.00%: 3,512 false alarms per hour, 5% of alarms are real
specificity 99.90%:   176 false alarms per hour, 50% of alarms are real
specificity 99.99%:    18 false alarms per hour, 91% of alarms are real
```

"98% accurate" would stop the line about once per second for nothing. This is the base-rate effect of [Chapter 3](../part-1/03-probability-statistics.md), measured in stopped machines.

**Decision.**

1. Fix the **optics** first: resolution, sharp focus, short exposure and even light from a low angle, so that defects cast shadows. At 333 mm/s, an exposure of 0.5 ms already smears the image by 0.17 mm, about one pixel.
2. Use a pretrained network on **tiles**. Raise the alarm threshold until false alarms are acceptable, and accept the lower recall that follows.
3. **Require agreement.** A real defect appears in overlapping tiles. Demanding two detections in the same place removes most random false alarms.
4. Do not stop the line. **Mark** the position and let a person check marked places at the end of the roll. Their decisions become new training data.

**Where the model breaks.** Neighbouring tiles are not independent: a wrinkle or a change of dye triggers many alarms at once. New fabrics look different from the training data, so test on fabric types the model has never seen, and plan to collect examples of each. Rare defects may have only a handful of images. In that case, a method that learns what *normal* fabric looks like and flags everything else can work better than a classifier.

## Pitfalls

- **Shrinking images until the object disappears.** Do the pixel calculation first.
- **Different preprocessing in training and production**, such as BGR and RGB swapped.
- **Random splits of video frames.** Neighbouring frames are nearly identical, so split by video.
- **Augmentation that changes the label.**

## Interview questions

??? question "Why are CNNs better than fully connected networks for images?"

    Each unit looks at a small area, and the same weights are used everywhere. That means far fewer parameters and features that are found wherever they appear.

??? question "What is the output size of a 32×32 input with a 5×5 kernel, stride 1 and no padding?"

    $(32 - 5)/1 + 1 = 28$, so 28 × 28.

??? question "What is transfer learning and why does it work?"

    Reusing a network trained on a large dataset. Its early layers learn general features such as edges and textures, so only the later part must adapt.

??? question "What is IoU and how is it used in detection?"

    The overlap of two boxes divided by their combined area. A detection counts as correct if its IoU with a true box passes a threshold such as 0.5. mAP averages precision over recall levels, classes and often thresholds.

??? question "What are the trade-offs between early and late fusion?"

    Early fusion can learn interactions but needs both inputs. Late fusion is simple and tolerates a missing input but cannot see meaning that lies in the combination.

??? question "How does CLIP classify without training examples?"

    Images and texts share one space. Embed a sentence for each label and choose the one closest to the image.

!!! abstract "On the job"

    Vision roles exist in manufacturing, retail, agriculture, medical imaging, identity checks and content moderation. Being able to reason about pixels, speed and false alarms sets you apart from people who only know models.
