# Grok Prompt Crafter

A small Python CLI that calls the [xAI Grok API](https://docs.x.ai/) and turns a short scene idea into a structured, photorealistic image-generation prompt.

It is a working example of building with Grok: one scene idea in, a reusable prompt out, with pose, clothing layers, hard/soft material contrast, lighting, and camera spelled out instead of a pile of adjectives.

## What it does

Given a short idea such as "a street portrait at dusk", the CLI sends it to Grok at the OpenAI-compatible endpoint `https://api.x.ai/v1/chat/completions` and returns:

- **Subject**
- **Pose**
- **Clothing layering**
- **Material contrast** (hard / soft)
- **Lighting**
- **Camera** (angle / lens)
- A single combined **prompt** a generator can use as-is
- A **negative prompt** that excludes anime, plastic-looking skin, and low-quality artifacts

Output is readable text by default, or JSON with `--json`.

The default model is `grok-4.7` (the current Grok flagship as of December 2026). You can pass another model with `--model`.

## Install

```bash
git clone https://github.com/lhy1599577042/grok-prompt-crafter.git
cd grok-prompt-crafter
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create an API key at [https://console.x.ai/](https://console.x.ai/) and export it. The program reads `XAI_API_KEY` from the environment and never writes it to disk.

```bash
export XAI_API_KEY="your_key_here"
```

## Usage

```bash
# From a short idea
python grok_prompt_crafter.py "A street portrait at dusk"

# From a text file
python grok_prompt_crafter.py --file examples/street-portrait-dusk.txt

# JSON output
python grok_prompt_crafter.py --json --file examples/cafe-window-morning.txt

# Choose a model
python grok_prompt_crafter.py --model grok-4.7 "A quiet morning by a cafe window"
```

You can also pipe an idea on stdin:

```bash
echo "A street portrait at dusk" | python grok_prompt_crafter.py
```

## Example output

The blocks below are **examples** of the output format. They are not a live API response.

### Text (example)

```
Subject
A young adult waiting at a rainy city crosswalk at dusk, umbrella folded at their side.

Pose
Standing still with weight on the front foot, shoulders slightly turned toward oncoming traffic, gaze looking down the wet street.

Clothing layering
A mid-length wool overcoat over a cotton button-down shirt, a knitted scarf tucked at the collar, and dark trousers above leather boots.

Material contrast (hard / soft)
Soft wool, knit, and cotton against hard wet asphalt, painted crosswalk lines, and metal traffic poles.

Lighting
Cool fading daylight mixed with warm shop windows and just-lit streetlamps; soft specular highlights on rain-slick pavement.

Camera (angle / lens)
Eye-level medium close-up, shallow depth of field, 85mm lens at f/1.8.

Prompt
Photorealistic dusk street portrait of a young adult at a rainy crosswalk, wool overcoat over a cotton shirt and knitted scarf, standing with weight on the front foot and looking down the wet street, cool twilight mixed with warm shop lights, rain-slick asphalt, 85mm f/1.8, natural skin texture, documentary color.

Negative prompt
anime, cartoon, illustration, plastic-looking skin, airbrushed skin, low quality, blur, noise, watermark, text, extra fingers, deformed anatomy, oversharpening, oversaturated colors
```

### JSON (example)

```json
{
  "subject": "A young adult waiting at a rainy city crosswalk at dusk, umbrella folded at their side.",
  "pose": "Standing still with weight on the front foot, shoulders slightly turned toward oncoming traffic, gaze looking down the wet street.",
  "clothing_layering": "A mid-length wool overcoat over a cotton button-down shirt, a knitted scarf tucked at the collar, and dark trousers above leather boots.",
  "material_contrast": "Soft wool, knit, and cotton against hard wet asphalt, painted crosswalk lines, and metal traffic poles.",
  "lighting": "Cool fading daylight mixed with warm shop windows and just-lit streetlamps; soft specular highlights on rain-slick pavement.",
  "camera": "Eye-level medium close-up, shallow depth of field, 85mm lens at f/1.8.",
  "prompt": "Photorealistic dusk street portrait of a young adult at a rainy crosswalk, wool overcoat over a cotton shirt and knitted scarf, standing with weight on the front foot and looking down the wet street, cool twilight mixed with warm shop lights, rain-slick asphalt, 85mm f/1.8, natural skin texture, documentary color.",
  "negative_prompt": "anime, cartoon, illustration, plastic-looking skin, airbrushed skin, low quality, blur, noise, watermark, text, extra fingers, deformed anatomy, oversharpening, oversaturated colors"
}
```

## 中文说明

这是一个用 Grok API 做的小工具：把一句简短的场景想法，扩写成结构化的写实图像提示词。输出包括主体、姿势、服饰分层、软硬材质对比、光线、镜头机位，以及可用的正向提示词和负向提示词（排除动漫风、塑料感皮肤和低质量瑕疵）。

```bash
export XAI_API_KEY="你的密钥"
python grok_prompt_crafter.py "黄昏街头人像"
python grok_prompt_crafter.py --json --file examples/street-portrait-dusk.txt
```

默认模型是 `grok-4.7`，接口为 `https://api.x.ai/v1/chat/completions`。上面的示例输出仅用于说明格式，不是一次真实 API 调用的结果。

## License

MIT. See [LICENSE](LICENSE).
