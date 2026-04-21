$ErrorActionPreference = "Stop"

# Run from repository root: E:\workspace\agentdemo
# Optional: set API key before running.
# $env:DEEPSEEK_API_KEY = "your_key"

# Recommended command (local images only)
python .\agent1\ppt_agent.py `
  --title "1234" `
  --paper ".\agent1\fodder\123.pdf" `
  --image-dir ".\agent1\fodder\image" `
  --output "123_3.pptx" `
  --model "deepseek-reasoner" `
  --base-url "https://api.deepseek.com" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"

# If local images are not enough, use this instead:
# python .\agent1\ppt_agent.py `
#   --title "Curator Paper Presentation" `
#   --paper ".\agent1\fodder\curator.pdf" `
#   --image-dir ".\agent1\fodder\image" `
#   --output "curator_demo_web.pptx" `
#   --model "deepseek-reasoner" `
#   --base-url "https://api.deepseek.com" `
#   --language "zh-CN" `
#   --total-slides 32 `
#   --max-regen 8 `
#   --allow-web-images `
#   --web-image-max 20 `
#   --footer-text "Internal Use Only"

