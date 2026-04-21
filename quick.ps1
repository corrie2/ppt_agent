$ErrorActionPreference = "Stop"

# Run from the ppt_agent directory itself, regardless of parent folder name.
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $ScriptDir

# Optional: set API key before running.
# $env:KIMIAPIKEY = "your_key"

# Recommended command (paper-only; auto-extract images from PDF)
python .\ppt_pipeline.py `
  --title "1234" `
  --paper ".\fodder\123.pdf" `
  --output "123_4.pptx" `
  --model "kimi2.5" `
  --base-url "https://api.moonshot.cn/v1" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"

# If you have a curated local image folder, add --image-dir:
# python .\ppt_pipeline.py `
#   --title "1234" `
#   --paper ".\fodder\123.pdf" `
#   --image-dir ".\fodder\image" `
#   --output "123_4.pptx" `
#   --model "kimi2.5" `
#   --base-url "https://api.moonshot.cn/v1" `
#   --language "zh-CN" `
#   --total-slides 32 `
#   --max-regen 8 `
#   --footer-text "Internal Use Only"

# If auto-extracted paper images are not enough, use this instead:
# python .\ppt_pipeline.py `
#   --title "Curator Paper Presentation" `
#   --paper ".\fodder\curator.pdf" `
#   --output "curator_demo_web.pptx" `
#   --model "kimi2.5" `
#   --base-url "https://api.moonshot.cn/v1" `
#   --language "zh-CN" `
#   --total-slides 32 `
#   --max-regen 8 `
#   --allow-web-images `
#   --web-image-max 20 `
#   --footer-text "Internal Use Only"

