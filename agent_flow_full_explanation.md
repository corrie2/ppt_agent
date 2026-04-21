# Agent1 鍏ㄦ祦绋嬩笌浠ｇ爜瑙ｉ噴

鏈枃瑙ｉ噴 `ppt_agent` 鐩綍涓嬭繖濂?PPT agent 鐨勬暣浣撹璁°€佽繍琛屾祦绋嬨€佸叧閿ā鍧楀叧绯伙紝浠ュ強鎸夋簮鐮侀『搴忕殑浠ｇ爜瀵艰銆?
閲嶇偣鏂囦欢锛?
- 涓诲叆鍙ｏ細[ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py)
- 璁″垝淇锛歔ppt_repair.py](/E:/workspace/agentdemo/ppt_agent/ppt_repair.py)
- 璇勫妯″潡锛歔ppt_review.py](/E:/workspace/agentdemo/ppt_agent/ppt_review.py)
- 鑷姩鐢熷浘锛歔image_create.py](/E:/workspace/agentdemo/ppt_agent/image_create.py)
- 鍥剧墖璇勫锛歔image_evaluation.py](/E:/workspace/agentdemo/ppt_agent/image_evaluation.py)
- 鍥剧墖鏀硅繘寤鸿锛歔image_improve.py](/E:/workspace/agentdemo/ppt_agent/image_improve.py)

---

## 1. 杩欎釜 agent 鏄仛浠€涔堢殑

杩欏 agent 鐨勭洰鏍囨槸锛?
1. 璇诲彇璁烘枃鍜屽浘鐗囩礌鏉愩€?2. 鐢?LLM 鐢熸垚涓€濂楃粨鏋勫寲 PPT 璁″垝銆?3. 鑷姩淇璁″垝涓殑瀛楁缂哄け銆佹ā鍧楅〉鏁颁笉瓒炽€佸崰浣嶅唴瀹圭瓑闂銆?4. 鐢ㄥ浘鐗囨绱㈡妸鍚堥€傜殑鍥惧垎閰嶅埌鍏蜂綋椤甸潰銆?5. 鎶婅鍒掓覆鏌撴垚 `.pptx`銆?6. 鐢?LLM 鍋氫袱闃舵璇勫锛?   - `plan-review`
   - `render-review`
7. 濡傛灉璐ㄩ噺涓嶅锛屽氨鎶婇棶棰樺弽棣堝洖涓嬩竴杞敓鎴愩€?8. 鏈€缁堟妸鏁磋疆杩愯鐨勬墍鏈変骇鐗╁啓鍒?`ppt_agent/artifacts/runs/<run_id>/`銆?
瀹冧笉鏄竴涓€滃彧鐢熸垚涓€娆℃枃妗堚€濈殑鑴氭湰锛岃€屾槸涓€涓甫闂幆鐨勫闃舵 agent锛?
- 鐢熸垚
- 淇
- 瀹氬悜淇
- 閰嶅浘
- 娓叉煋
- 璇勫
- 鍐嶇敓鎴?
---

## 2. 绔埌绔繍琛屾祦绋?
涓绘祦绋嬪叆鍙ｅ湪 [ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py#L2193) 鐨?`main()`銆?
瀹屾暣娴佺▼濡備笅锛?
1. 瑙ｆ瀽鍛戒护琛屽弬鏁?`parse_args()`
2. 妫€鏌ヨ鏂囪矾寰勫拰鍥剧墖鐩綍鏄惁瀛樺湪
3. 閫夋嫨 provider / model / base_url / API key
4. 鍒涘缓鏈疆杩愯涓婁笅鏂?`RunContext`
5. 璇诲彇璁烘枃鏂囨湰
6. 鏀堕泦鏈湴鍥剧墖骞舵娊鍙栧厓鏁版嵁
7. 鍐?`images/local_index.json`
8. 濡傛灉鍏佽鑱旂綉琛ュ浘锛屽垯涓嬭浇 web 鍥剧墖
9. 杩涘叆 attempt 寰幆锛?   - 鐢?LLM 鐢熸垚 raw plan
   - 鍐?`plan/raw_plan_attemptN.json`
   - 鐢?`ppt_repair.normalize_plan(...)` 瑙勮寖鍖栧拰 repair
   - 濡傛灉瀛樺湪楂橀闄?repair 椤碉紝瀹氬悜 LLM 閲嶅啓杩欎簺椤?   - 鐢?embedding + 鍏冩暟鎹害鏉熼厤鍥?   - 娓叉煋 `ppt/<stem>.attemptN.pptx`
   - 璺宠繃璇勫鏃剁洿鎺ヨ緭鍑?   - 鍚﹀垯鍋?`plan-review` + `render-review`
   - 鍐?`eval/eval_attemptN.json`
   - 鏇存柊 `manifest.json`
   - 鍐冲畾缁х画銆佹彁鍓嶅仠姝€佹垨杈撳嚭鏈€缁堢増鏈?
杩欏氨鏄繖濂?agent 鐨勯鏋躲€?
---

## 3. 杩愯浜х墿鐩綍

褰撳墠榛樿浜х墿鏍圭洰褰曟槸锛?
- `E:\workspace\agentdemo\ppt_agent\artifacts`

姣忔杩愯鐨勭洰褰曠粨鏋勶細

```text
ppt_agent/artifacts/
  runs/
    <run_id>/
      manifest.json
      logs/
        run.log
      ppt/
        xxx.attempt1.pptx
        xxx.attempt2.pptx
        xxx.final.pptx
      eval/
        eval_attempt1.json
        eval_attempt2.json
      images/
        local_index.json
        web/
        generated/
        image_eval/
      plan/
        raw_plan_attempt1.json
        normalized_plan_attempt1.json
        raw_plan_attempt2.json
        normalized_plan_attempt2.json
```

杩欎釜璁捐鐨勭洰鐨勬湁涓変釜锛?
1. 鍗曟杩愯鐨勪骇鐗╀笉浜掔浉瑕嗙洊
2. 鍙互鍥炴函姣忚疆鍒板簳鐢熸垚浜嗕粈涔?3. 鍑洪敊鏃朵篃鑳界煡閬撴祦绋嬪仠鍦ㄥ摢涓€姝?
---

## 4. 妯″潡涔嬮棿鐨勫叧绯?
### 4.1 涓诲崗璋冭€咃細`ppt_agent.py`

`ppt_agent.py` 璐熻矗锛?
- 鍙傛暟澶勭悊
- provider / model / API key 閫夋嫨
- 璁烘枃涓庡浘鐗囧姞杞?- 璋冪敤 LLM 鐢熸垚璁″垝
- 璋冪敤 `ppt_repair.py` 淇璁″垝
- 璋冪敤 `ppt_review.py` 璇勫
- 璋冪敤 `image_create.py` 鑷姩琛ュ浘
- 娓叉煋 PPT
- 鍐?manifest / eval / logs / plan 蹇収

### 4.2 璁″垝淇鍣細`ppt_repair.py`

`ppt_repair.py` 璐熻矗锛?
- 鎶?LLM 杩斿洖鐨?raw JSON 瑙勮寖鍖栨垚绋冲畾 schema
- 鑷姩琛ユā鍧椼€佽ˉ slide銆佽ˉ bullets銆佽ˉ conclusion
- 鍖哄垎锛?  - 鍚堟硶鎬т慨澶?  - 鍐呭鎬т慨澶?- 鐢熸垚 `repair_report`
- 鍚堝苟 targeted repair 鐨勫崟椤典慨澶嶇粨鏋?
### 4.3 璇勫鍣細`ppt_review.py`

`ppt_review.py` 璐熻矗锛?
- 鎶?plan 鎽樿鍖栫粰 LLM 璇勫
- 鎶婃覆鏌撳悗鐨?PPT 鎽樿鍖栫粰 LLM 璇勫
- 缁熶竴 plan-review / render-review 杩斿洖鏍煎紡

### 4.4 鍥剧墖瀛愮郴缁?
鍥剧墖閮ㄥ垎鍒嗘垚涓変釜鏂囦欢锛?
- [image_create.py](/E:/workspace/agentdemo/ppt_agent/image_create.py)
  - 鑷姩琛ュ浘
  - 鍥剧墖鐭㈤噺 spec
  - 鍥剧墖閲嶇敓鎴愬惊鐜?- [image_evaluation.py](/E:/workspace/agentdemo/ppt_agent/image_evaluation.py)
  - 瀵硅嚜鍔ㄧ敓鎴愬浘鐗囧仛 LLM 璇勫
- [image_improve.py](/E:/workspace/agentdemo/ppt_agent/image_improve.py)
  - 鍩轰簬澶辫触鍘熷洜鐢熸垚涓嬩竴杞敼鍥惧缓璁?
---

## 5. `ppt_agent.py` 婧愮爜椤哄簭瑙ｉ噴

涓嬮潰鎸?[ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py) 鐨勪唬鐮侀『搴忚В閲娿€?
### 5.1 甯搁噺鍖?
- `MODULES`锛岀害 [33]
  - 瀹氫箟鍥哄畾 4 涓ā鍧楋細
    - A Background
    - B Method
    - C Analysis & Experiments
    - D Conclusion
- `CHAIN`锛岀害 [40]
  - 瀹氫箟鏁村鍙欎簨閾撅紝绾︽潫 deck 搴旇鎬庝箞璁叉晠浜嬨€?- `AGENT_DIR` / `DEFAULT_ARTIFACT_ROOT`锛岀害 [44]-[45]
  - 瀹氫箟榛樿浜х墿鐩綍鍦?`ppt_agent/artifacts`銆?- `PROVIDER_SPECS`锛岀害 [60]
  - 瀹氫箟姣忎釜 provider 鐨勶細
    - 榛樿 base URL
    - 鍐呯疆妯″瀷鍒楄〃
    - env key 鎻愮ず璇?- `MODEL_ALIASES`锛岀害 [97]
  - 鎶婁竴浜涚敤鎴峰父鍐欑殑鍒悕鏄犲皠鍒扮湡瀹炴ā鍨嬪悕銆?
杩欓儴鍒嗙殑璁捐閫昏緫鏄細鎶娾€滅粡甯稿彉鍖栫殑杩愯绛栫暐鈥濋泦涓负甯搁噺锛岄伩鍏嶆暎钀藉埌涓绘祦绋嬮噷銆?
### 5.2 鏁版嵁缁撴瀯

- `PaperDoc`锛岀害 [107]
  - 涓€绡囪鏂囩殑缁撴瀯锛?    - `path`
    - `text`
- `ImageAsset`锛岀害 [113]
  - 涓€寮犲浘鐨勭粨鏋勶細
    - `path`
    - `tokens`
    - `caption`
    - `ocr_text`
    - `figure_type`
    - `source_paper`
    - `source_section`
    - `figure_id`
    - `keywords`
    - `embedding`
- `RunContext`锛岀害 [127]
  - 涓€娆¤繍琛岀殑鍏ㄩ儴璺緞涓婁笅鏂囷細
    - `run_dir`
    - `ppt_dir`
    - `eval_dir`
    - `plan_dir`
    - `log_dir`
    - `image_dir`
    - `web_image_dir`
    - `generated_image_dir`
    - `image_eval_dir`
    - `local_index_path`
    - `manifest_path`
    - `log_path`
    - `final_ppt_path`

璁捐閫昏緫锛?
- `PaperDoc` 鍜?`ImageAsset` 璐熻矗鈥滃唴瀹瑰璞♀€?- `RunContext` 璐熻矗鈥滄枃浠剁郴缁熷璞♀€?
杩欐槸涓€涓吀鍨嬬殑鈥滄暟鎹唴瀹光€濆拰鈥滆繍琛岀姸鎬佲€濆垎绂荤殑璁捐銆?
### 5.3 杩愯鐩綍涓?manifest 鐩稿叧鍑芥暟

- `slugify(...)`锛岀害 [146]
  - 鎶婃爣棰樸€佹ā鍨嬪悕绛夎浆鎴愰€傚悎璺緞鐨?slug銆?- `build_run_id(...)`锛岀害 [151]
  - 鐢熸垚 run_id锛?    - 鏃堕棿鎴?    - 鏍囬 slug
    - provider slug
    - model slug
    - hash8
- `normalize_output_name(...)`锛岀害 [160]
  - 缁熶竴杈撳嚭鏂囦欢鍚嶏紝寮哄埗琛?`.pptx`
- `prepare_run_context(...)`锛岀害 [167]
  - 鍒涘缓鍗曟 run 鐨勬墍鏈夌洰褰?  - 璁＄畻 `final_ppt_path`
  - 鐢熸垚 `manifest_path`銆乣log_path`銆乣local_index_path`
- `manifest_relpath(...)`锛岀害 [207]
  - 鎶婄粷瀵硅矾寰勫彉鎴愮浉瀵?run 鐩綍鐨勮矾寰勶紝鏂逛究 manifest 鍙
- `write_run_manifest(...)`锛岀害 [215]
  - 鍐?`manifest.json`
- `append_run_log(...)`锛岀害 [219]
  - 杩藉姞鍐?`logs/run.log`
- `image_asset_index_entry(...)`锛岀害 [225]
  - 鎶?`ImageAsset` 杞垚閫傚悎鍐欏叆 JSON 鐨勭粨鏋?- `write_local_image_index(...)`锛岀害 [238]
  - 鍐?`images/local_index.json`

璁捐閫昏緫锛?
- 鎵€鏈夊拰鈥滀骇鐗╄惤鐩樷€濇湁鍏崇殑閫昏緫闆嗕腑鍦ㄤ竴璧?- 涓绘祦绋嬪彧璋冪敤杩欎簺鍑芥暟锛屼笉鑷繁鎷艰矾寰?
杩欏氨鏄?`RunContext` 璁捐鐨勬牳蹇冧环鍊笺€?
### 5.4 鏂囨湰鍜屾帓鐗堝皬宸ュ叿

杩欎簺鍑芥暟涓昏鏈嶅姟娓叉煋鍜?prompt 鍘嬬缉锛?
- `parse_rgb(...)`锛岀害 [247]
- `style_text(...)`锛岀害 [252]
- `truncate_text(...)`锛岀害 [259]
- `compact_text_for_llm(...)`锛岀害 [266]
- `set_shape_text(...)`锛岀害 [283]
- `bullet_lines(...)`锛岀害 [293]
- `parse_bool_flag(...)`锛岀害 [298]
- `is_interactive_session(...)`锛岀害 [312]
- `estimate_layout_risk(...)`锛岀害 [319]

璁捐閫昏緫锛?
- 娓叉煋鍓嶅氨鍋氭枃鏈鍓紝闄嶄綆 overflow 椋庨櫓
- LLM 鍓嶅氨鍋氭枃鏈帇缂╋紝闄嶄綆 timeout 椋庨櫓

### 5.5 璁烘枃璇诲彇涓庡浘鐗囧厓鏁版嵁鎶藉彇

杩欎竴娈垫槸鍥剧墖妫€绱㈢郴缁熺殑鍩虹銆?
- `read_paper(...)`锛岀害 [343]
  - 璇?pdf / md / txt
- `tokenize_text(...)`锛岀害 [355]
  - 鏂囨湰鍒嗚瘝
- `guess_figure_id(...)`锛岀害 [359]
  - 鐚?`Figure 3` / `Table 4` 杩欑鏍囪瘑
- `parse_paper_sections(...)`锛岀害 [373]
  - 绮楀垏璁烘枃绔犺妭
- `detect_figure_mentions(...)`锛岀害 [410]
  - 浠庤鏂囬噷鎶藉浘琛ㄦ彁鍙?- `prepare_paper_index(...)`锛岀害 [429]
  - 鏋勫缓璁烘枃绱㈠紩锛岀敤浜庡浘鐗囨函婧?- `normalize_keywords(...)`锛岀害 [446]
- `prettify_stem(...)`锛岀害 [464]
- `extract_image_ocr_text(...)`锛岀害 [468]
  - OCR锛屽彲閫夊惎鐢?- `infer_figure_type(...)`锛岀害 [486]
  - 缁欏浘鐗囧垎绫伙細
    - `experiment_figure`
    - `method_diagram`
    - `system_architecture`
    - `table_screenshot`
- `text_to_embedding(...)`锛岀害 [499]
  - 鏈湴杞婚噺 embedding
- `cosine_similarity(...)`锛岀害 [518]
- `image_sidecar_path(...)`锛岀害 [524]
- `pick_best_section(...)`锛岀害 [528]
- `find_best_paper_context(...)`锛岀害 [540]
- `load_image_asset_sidecar(...)`锛岀害 [563]
- `save_image_asset_sidecar(...)`锛岀害 [573]
- `build_image_asset(...)`锛岀害 [588]
  - 杩欐槸鍥剧墖鍏冩暟鎹瀯寤虹殑鏍稿績鍏ュ彛
- `summarize_image_assets(...)`锛岀害 [643]
  - 鎶婂浘鐗囧垪琛ㄥ帇缂╂垚 prompt 閲岀殑鎽樿
- `collect_images(...)`锛岀害 [661]
  - 閬嶅巻鍥剧墖鐩綍锛屾瀯寤烘墍鏈?`ImageAsset`

璁捐閫昏緫锛?
杩欓儴鍒嗘湰璐ㄦ槸鍦ㄥ仛涓€涓交閲忕骇鏈湴鍥剧墖绱㈠紩绯荤粺銆傚畠涓嶅啀渚濊禆鏂囦欢鍚?token overlap锛岃€屾槸鍩轰簬锛?
- caption
- OCR
- figure type
- source paper / section
- figure id
- keywords
- embedding

鏉ュ仛鏇寸ǔ鐨勫浘鐗囧尮閰嶃€?
### 5.6 Web 琛ュ浘

- `safe_stem(...)`锛岀害 [672]
- `derive_web_image_queries(...)`锛岀害 [677]
  - 浠庢爣棰樺拰璁烘枃鍐呭鎶芥煡璇㈣瘝
- `fetch_wikimedia_images(...)`锛岀害 [736]
- `fetch_bing_images(...)`锛岀害 [798]
- `fetch_web_images_prefer_bing(...)`锛岀害 [873]
  - 鍏?Bing锛屽悗 Wikimedia

璁捐閫昏緫锛?
- 鏈湴鍥句笉澶熸椂鍐嶈仈缃?- 涓嶆妸鑱旂綉琛ュ浘浣滀负榛樿璺緞
- 鑱旂綉鍥剧墖涔熶細杩涘叆鍚屾牱鐨?`ImageAsset` 绱㈠紩浣撶郴

### 5.7 Provider / 妯″瀷 / API key 璺敱

- `choose_provider(...)`锛岀害 [886]
- `choose_model(...)`锛岀害 [909]
- `fetch_available_models(...)`锛岀害 [937]
- `ensure_model_access(...)`锛岀害 [955]
- `choose_kimi_thinking_mode(...)`锛岀害 [998]
- `get_api_key(...)`锛岀害 [1018]

璁捐閫昏緫锛?
杩欓儴鍒嗙殑鐩爣鏄妸鈥滅敤鎴疯緭鍏ョ殑 provider/model鈥濆彉鎴愨€滅湡姝ｅ彲鐢ㄧ殑 provider/model/key 缁勫悎鈥濄€?
鍏抽敭鐐癸細

1. 灏介噺鍏佽浜や簰寮忛€夋嫨
2. 闈炰氦浜掓椂鑷姩鍥為€€
3. 鍏堢湅 `/models` 鑳藉惁璁块棶锛岄伩鍏嶆ā鍨嬩笉鍙敤鍚庢墠鍦ㄧ敓鎴愰樁娈靛穿
4. provider 鍖归厤鐨?env key 浼樺厛

### 5.8 閰嶉鍜?LLM 璇锋眰

- `distribute_counts(...)`锛岀害 [1092]
  - 鎸夋€婚〉鏁版妸 A/B/C/D 鍒嗛厤鍒板悇妯″潡
- `call_llm_json(...)`锛岀害 [1109]
  - 杩欐槸鏁翠釜 agent 鐨?LLM 璇锋眰鏍稿績鍑芥暟

`call_llm_json(...)` 鐨勮亴璐ｏ細

1. 浼樺厛灏濊瘯 Responses API
2. 涓嶆敮鎸佹椂璧?Chat Completions
3. 鏀寔 Kimi 娴佸紡杈撳嚭
4. 缁熶竴澶勭悊锛?   - 429
   - 5xx
   - timeout
   - overloaded
   - JSON decode failure
5. 瓒呮椂鍚庡仛鏈€鍚庝竴娆?extended-timeout fallback

璁捐閫昏緫锛?
- 鎵€鏈夆€滆窡涓婃父妯″瀷鎵撲氦閬撶殑涓嶇ǔ瀹氭€р€濋泦涓敹鍙ｅ埌涓€涓嚱鏁?- 杩欐牱涓绘祦绋嬪彧绠′笟鍔★紝涓嶇寮傚父缁嗚妭

### 5.9 璇█涓庡彊浜嬮樁娈?
- `is_zh_language(...)`锛岀害 [1331]
- `target_language_name(...)`锛岀害 [1335]
- `ui_labels(...)`锛岀害 [1339]
- `sigmod_flow_roadmap(...)`锛岀害 [1377]
- `sigmod_module_stages(...)`锛岀害 [1383]
- `sigmod_stage_for_slide(...)`锛岀害 [1400]

璁捐閫昏緫锛?
- 缁熶竴澶勭悊 zh / en
- 缁熶竴澶勭悊 SIGMOD 椋庢牸鍙欎簨缁撴瀯

### 5.10 璁″垝鐢熸垚涓庡畾鍚戜慨澶?
- `build_plan_with_llm(...)`锛岀害 [1411]
  - 璁?LLM 鎸夊浐瀹?schema 鐢熸垚鏁村 deck
- `build_targeted_slide_repairs_with_llm(...)`锛岀害 [1544]
  - 涓撻棬閲嶅啓楂橀闄╅〉锛屼笉閲嶅啓鍏?deck

璁捐閫昏緫锛?
杩欎袱涓嚱鏁板搴斾袱绉嶇敓鎴愭ā寮忥細

1. 鍒濆鏁村鐢熸垚
2. 楂橀闄╅〉灞€閮ㄥ啀鐢熸垚

### 5.11 鍥剧墖妫€绱笌鍒嗛厤

- `match_score(...)`锛岀害 [1658]
  - 鍘嗗彶閬楃暀鐨?token 鍖归厤鍒嗘暟
- `infer_desired_figure_types(...)`锛岀害 [1663]
  - 浠?slide 鏂囨湰鎺ㄦ柇鈥滄兂瑕佷粈涔堝浘鈥?- `build_slide_retrieval_text(...)`锛岀害 [1685]
  - 鎶?slide 鍘嬫垚妫€绱?query text
- `score_image_asset(...)`锛岀害 [1699]
  - 璁＄畻鍥剧墖鍊欓€夊垎鏁帮細
    - embedding 鐩镐技搴?    - keyword overlap
    - figure type bonus
    - figure id bonus
    - caption bonus
- `assign_images(...)`锛岀害 [1716]
  - 鐪熸鎶婂浘鍒嗛厤缁欏悇涓?slide

`assign_images(...)` 鐨勫叧閿鍒欙細

1. 妯″潡 C 寮哄埗鏈夊浘
2. 闈?C 椤靛鏋滃尮閰嶅お寮憋紝闄嶇骇涓虹函鏂囨湰椤?3. 涓€鍥句竴鐢?4. 濡傛灉鍥剧墖涓嶅锛岃皟鐢ㄨ嚜鍔ㄧ敓鍥?5. divider 鍥惧崟鐙寫锛屼笉鍗犳鏂囧浘閰嶉

璁捐閫昏緫锛?
杩欐槸鏁翠釜 agent 鐨勬牳蹇冭川閲忓叧鍗′箣涓€锛屽洜涓衡€滃浘閿欎簡鈥濋€氬父姣斺€滄病鍥锯€濇洿绯熴€?
### 5.12 娓叉煋

- `add_footer(...)`锛岀害 [1836]
- `add_picture_contain(...)`锛岀害 [1846]
  - 鍥剧墖绛夋瘮缂╂斁锛屼笖蹇呰鏃惰浆涓?pptx 鍏煎鏍煎紡
- `add_text_explain_sketch(...)`锛岀害 [1903]
  - 绾枃鏈〉鐨勫彸渚хず鎰忓浘
- `add_vector_figure_from_spec(...)`锛岀害 [1927]
  - 鐢ㄥ悜閲?spec 鐩存帴鍦?PPT 涓敾鍥?- `render_ppt(...)`锛岀害 [2012]
  - 鏈€缁堟覆鏌撴暣濂?deck

璁捐閫昏緫锛?
- 鏍囬/鍒嗛殧椤典笉鏀炬鏂囧浘
- 姝ｆ枃榛樿宸︽枃鍙冲浘
- 鏂囨湰杩囧鏃惰鍋氭帶鍒?- 鍏佽 text-only 椤典娇鐢ㄧず鎰忓浘杈呭姪琛ㄨ揪

### 5.13 鍙傛暟瑙ｆ瀽

- `parse_args()`锛岀害 [2156]

杩欓噷瀹氫箟鐨勪笉鏄櫘閫氳剼鏈弬鏁帮紝鑰屾槸鏁村 agent 鐨勮繍琛屽绾︼紝鍖呮嫭锛?
- 杈撳叆
- 妯″瀷
- 璇█
- 閲嶇敓鎴愭鏁?- 鍥剧墖閲嶇敓鎴愭鏁?- web 琛ュ浘
- skip-review
- artifact-root
- run-id

### 5.14 涓绘祦绋?`main()`

`main()` 鍦?[ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py#L2193)銆?
瀹冪殑鑱岃矗鍙互鎸夐『搴忕悊瑙ｄ负锛?
1. 鍙傛暟鍜岃矾寰勬鏌?2. provider/model/key 鍐冲畾
3. 鍒涘缓 `RunContext`
4. 璇诲彇璁烘枃
5. 鏀堕泦鍥剧墖骞跺啓鏈湴绱㈠紩
6. 鍙€夎仈缃戣ˉ鍥?7. 鍒濆鍖?manifest
8. 杩涘叆 attempt 寰幆
9. 姣忚疆锛?   - 鐢熸垚 raw plan
   - 鍐?raw plan
   - normalize
   - targeted repair
   - assign_images
   - 鍐?normalized plan
   - render
   - review 鎴?skip-review
   - 鍐?eval
   - 鏇存柊 manifest
   - 鍐冲畾缁х画杩樻槸缁撴潫

杩欓儴鍒嗕篃鎵胯浇浜嗕笁涓噸瑕佺殑鈥滃け璐ヤ繚鎶も€濓細

1. `early_stop_reason`
   - 杩炵画涓夎疆鏃犳彁鍗?   - issues 鏈В鍐充笖鍙樺
2. `review_failed`
   - review 鎶涘紓甯镐篃浼氳惤鐩樺け璐ユ€?eval
3. `skip-review`
   - 鐢ㄤ簬闀块摼璺啋鐑熼獙璇?
---

## 6. `ppt_repair.py` 浠ｇ爜瑙ｉ噴

### 6.1 `normalize_plan(...)`

鍏ュ彛鍦?[ppt_repair.py](/E:/workspace/agentdemo/ppt_agent/ppt_repair.py#L4)銆?
瀹冭礋璐ｆ妸 LLM 鐨?raw plan 淇垚鍙互绋冲畾娓叉煋鍜岃瘎瀹＄殑缁撴瀯銆?
鏍稿績鍔ㄤ綔锛?
1. 鏍￠獙妯″潡鏄惁瀛樺湪
2. 妯″潡涓嶅瓨鍦ㄦ椂鑷姩琛ユā鍧?3. slide 涓嶆槸瀵硅薄鏃朵涪寮?4. bullets 涓嶅鏃惰嚜鍔ㄨˉ榻?5. `core_message` 缂哄け鏃朵粠 bullets 鍥炲～
6. `image_part_mapping` 缂哄け鏃惰嚜鍔ㄨˉ鍗犱綅鏄犲皠
7. 妯″潡 C 缂?`experiment_conclusion` 鏃惰ˉ榛樿鍊?8. 缂?`innovation_detail` / `data_structure_explanation` 鏃惰ˉ榛樿鍊?9. slide 鏁颁笉瓒虫椂鑷姩琛ユ暣椤?10. 鐢熸垚 `repair_report`

杩欓儴鍒嗚璁￠€昏緫鏄細

- LLM 涓嶅彲闈狅紝杈撳嚭 schema 蹇呴』浜屾鏀舵暃
- repair 蹇呴』鍙拷韪紝鎵€浠ヨ鏈?`repair_report`

### 6.2 `merge_targeted_slide_repairs(...)`

鍏ュ彛鍦?[ppt_repair.py](/E:/workspace/agentdemo/ppt_agent/ppt_repair.py#L268)銆?
鑱岃矗锛?
1. 鎺ユ敹 targeted repair 杩斿洖鐨勫眬閮?slide 鏁版嵁
2. 鎵惧埌鍘?plan 瀵瑰簲 slide
3. 鐢ㄦ柊鐨勫瓧娈佃鐩栨棫瀛楁
4. 淇濈暀鍘熸湁 repair 鍏冧俊鎭?5. 鏍囪 `repair_origin=targeted_llm_repair`

---

## 7. `ppt_review.py` 浠ｇ爜瑙ｉ噴

### 7.1 `summarize_plan_for_eval(...)`

鍏ュ彛鍦?[ppt_review.py](/E:/workspace/agentdemo/ppt_agent/ppt_review.py#L16)銆?
浣滅敤锛?
- 鎶婂畬鏁?plan 鍘嬫垚涓€浠介€傚悎 LLM 璇勫鐨勬枃鏈憳瑕?- 鍖呭惈锛?  - title
  - core_message
  - use_image
  - sigmod_stage
  - conclusion
  - innovation
  - data structure
  - bullets
  - mapping
  - layout risk

### 7.2 `summarize_rendered_ppt_for_review(...)`

鍏ュ彛鍦?[ppt_review.py](/E:/workspace/agentdemo/ppt_agent/ppt_review.py#L41)銆?
浣滅敤锛?
- 鎵撳紑娓叉煋鍚庣殑 `.pptx`
- 缁熻姣忛〉锛?  - shape 鏁?  - picture 鏁?  - 鏂囨湰鏍蜂緥
- 缁?render-review 鎻愪緵缁撴瀯鍖栨憳瑕?
### 7.3 `evaluate_plan_review(...)`

鍏ュ彛鍦?[ppt_review.py](/E:/workspace/agentdemo/ppt_agent/ppt_review.py#L95)銆?
浣滅敤锛?
- 鎶?plan summary 浜ょ粰 LLM锛岃姹備粠缁撴瀯銆佹妧鏈繁搴︺€佸垱鏂般€佹暟鎹粨鏋勩€佸浘鏂囦竴鑷存€с€佹ā鍧?C 瀹為獙璐ㄩ噺绛夎搴︽墦鍒嗐€?
### 7.4 `evaluate_render_review(...)`

鍏ュ彛鍦?[ppt_review.py](/E:/workspace/agentdemo/ppt_agent/ppt_review.py#L178)銆?
浣滅敤锛?
- 瀵规覆鏌撶粨鏋滅殑瑙嗚璐ㄩ噺銆佸畬鏁存€с€佹枃鏈瘑搴︺€佸浘鐗囨暟閲忕瓑鍋氳瘎瀹°€?
璁捐閫昏緫锛?
- plan-review 鐪嬧€滃唴瀹硅鍒掑涓嶅鈥?- render-review 鐪嬧€滄覆鏌撳嚭鏉ュ儚涓嶅儚鏍封€?
---

## 8. 鍥剧墖瀛愮郴缁熻В閲?
### 8.1 `image_create.py`

鍏抽敭鍏ュ彛锛?
- `_slide_contexts(...)`锛岀害 [22]
- `_llm_json(...)`锛岀害 [58]
- `_generate_visual_spec_with_llm(...)`锛岀害 [194]
- `_draw_image_from_spec(...)`锛岀害 [249]
- `_build_svg_from_spec(...)`锛岀害 [332]
- `_write_vector_artifacts(...)`锛岀害 [399]
- `generate_images_with_quality_loop(...)`锛岀害 [407]

娴佺▼鏄細

1. 浠庨渶瑕佽ˉ鍥剧殑 slide 鎻愬彇涓婁笅鏂?2. 璁?LLM 鍏堢敓鎴愨€滃浘鐨勮摑鍥?spec鈥?3. 鏍规嵁 spec 鐢熸垚 png / svg / vector json
4. 璋冪敤鍥剧墖璇勫
5. 鍒嗘暟涓嶅灏辫皟鐢?`image_improve.py` 鐢熸垚鏀瑰浘寤鸿
6. 缁х画涓嬩竴杞?
### 8.2 `image_evaluation.py`

鍏抽敭鍏ュ彛锛?
- `evaluate_generated_image_quality(...)`锛岀害 [34]

浣滅敤锛?
1. 濡傛灉妯″瀷鏀寔瑙嗚鎺ュ彛锛屽氨鐩存帴鐪嬪浘璇勫
2. 濡傛灉瑙嗚鎺ュ彛涓嶆敮鎸侊紝灏卞洖閫€鍒板熀浜庡浘鐗?metadata 鐨勬枃鏈瘎瀹?
### 8.3 `image_improve.py`

鍏抽敭鍏ュ彛锛?
- `suggest_image_improvements(...)`锛岀害 [9]

浣滅敤锛?
- 璇诲彇鍥剧墖璇勫缁撴灉锛岀敓鎴愪笅涓€杞洿鍏蜂綋鐨勫浘鍍忔敼杩涙彁绀恒€?
---

## 9. 杩欏 agent 鐨勬牳蹇冭璁￠€昏緫

### 9.1 涓轰粈涔堣鍒?`ppt_agent.py` / `ppt_repair.py` / `ppt_review.py`

鍘熷洜鏄妸涓夌被鑱岃矗鎷嗗紑锛?
1. 涓荤紪鎺?2. 璁″垝淇
3. 璐ㄩ噺璇勫

杩欐牱姣忎釜妯″潡閮芥洿瀹规槗鏀癸紝鑰屼笖澶辫触鏃舵洿瀹规槗瀹氫綅銆?
### 9.2 涓轰粈涔堣鏈?`repair_report`

鍥犱负杩欏绯荤粺骞朵笉瀹屽叏淇′换 LLM銆?
濡傛灉娌℃湁 `repair_report`锛屼綘鐪嬫渶缁?deck 鏃舵棤娉曠煡閬擄細

- 鍝簺椤垫槸妯″瀷鍘熺敓鐢熸垚鐨?- 鍝簺椤垫槸瑙勫垯鑷姩琛ュ嚭鏉ョ殑
- 鍝簺瀛楁琚埅鏂繃
- 鍝簺椤靛睘浜庨珮椋庨櫓鑷姩淇椤?
杩欎細璁╁悗缁畾浣嶈川閲忛棶棰樺嚑涔庡け鏄庛€?
### 9.3 涓轰粈涔堣鏈?`RunContext`

鍥犱负娌℃湁 `RunContext` 鏃讹紝璺緞浼氭暎钀藉湪锛?
- render
- review
- image generation
- manifest
- cache

瀵艰嚧锛?
- 璺緞纭紪鐮?- 浜х墿瑕嗙洊
- 寰堥毦杩借釜鍗曟杩愯

`RunContext` 鐨勪綔鐢ㄥ氨鏄妸杩欎簺璺緞缁熶竴鏀跺彛銆?
### 9.4 涓轰粈涔?review 瑕佹媶鎴愪袱娈?
鍥犱负鈥滃唴瀹归棶棰樷€濆拰鈥滄覆鏌撻棶棰樷€濇槸涓ょ被涓嶅悓閿欒锛?
- plan-review 鍏虫敞閫昏緫銆佽瘉鎹€佹ā鍧楃粨鏋?- render-review 鍏虫敞鐗堝紡銆侀噸鍙犮€佸彲璇绘€?
鎷嗗紑鍚庨棶棰樻洿瀹规槗瀹氬悜淇€?
### 9.5 涓轰粈涔堝急鍖归厤鏃跺畞鍙笉閰嶅浘

鍥犱负杩欏绯荤粺鐨勭粡楠屽垽鏂槸锛?
- 閿欏浘姣旀棤鍥炬洿浼?deck

鎵€浠ュ綋鍓嶇瓥鐣ユ槸锛?
- 妯″潡 C锛氬繀椤绘湁鍥?- 闈炴ā鍧?C锛氬急鍖归厤鍙檷绾т负绾枃鏈?
### 9.6 涓轰粈涔堣鍔?review failure persistence

鍥犱负闀块摼璺噷锛屾渶鐥涚殑涓嶆槸鈥滃け璐モ€濓紝鑰屾槸鈥滃け璐ユ椂娌℃湁缁撹鏂囦欢鈥濄€?
鐜板湪鍗充娇 review 宕╀簡锛屼篃浼氭湁锛?
- 褰撳墠 attempt 鐨?PPT
- 澶辫触鎬?eval JSON
- manifest 鐘舵€?- run.log

杩欒兘鏄庢樉鎻愰珮鎺掗殰鏁堢巼銆?
---

## 10. 涓€娆″吀鍨嬭繍琛岄噷浼氬彂鐢熶粈涔?
鍋囪浣犺繍琛岋細

```powershell
python .\ppt_agent\ppt_agent.py `
  --title "Curator Paper Presentation" `
  --paper ".\ppt_agent\fodder\curator.pdf" `
  --image-dir ".\ppt_agent\fodder\image" `
  --output "curator_demo.pptx" `
  --provider kimi `
  --model kimi-k2-0905-preview `
  --language zh-CN
```

绯荤粺鍐呴儴鍙戠敓鐨勪簨鎯呮槸锛?
1. 鍐冲畾鏈疆 `run_id`
2. 鍒涘缓 `ppt_agent/artifacts/runs/<run_id>/...`
3. 璇?`curator.pdf`
4. 缁欐湰鍦板浘鐗囨瀯寤?`ImageAsset` 鍜?sidecar
5. 鍐?`images/local_index.json`
6. 璁?LLM 鐢熸垚 PPT 璁″垝
7. 鐢?`normalize_plan(...)` 淇?plan
8. 濡傛灉鏌愪簺椤甸闄╅珮锛屽啀灞€閮ㄤ慨杩欎簺椤?9. 鍒嗛厤鍥剧墖
10. 濡傛灉鍥句笉澶熷垯鑷姩鐢熷浘
11. 娓叉煋 `.pptx`
12. 鍋?plan-review 鍜?render-review
13. 鍐?`eval_attemptN.json`
14. 鏇存柊 `manifest.json` 鍜?`logs/run.log`
15. 鐩村埌閫氳繃鎴栧仠姝?
---

## 11. 闃呰婧愮爜鐨勬帹鑽愰『搴?
濡傛灉浣犺鐪熸璇昏繖濂椾唬鐮侊紝寤鸿椤哄簭涓嶆槸浠庡ご纭 2600 琛岋紝鑰屾槸锛?
1. 鍏堢湅 [ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py#L2193) 鐨?`main()`
2. 鍐嶇湅 [ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py#L167) 鐨?`prepare_run_context(...)`
3. 鍐嶇湅 [ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py#L1411) 鐨?`build_plan_with_llm(...)`
4. 鍐嶇湅 [ppt_repair.py](/E:/workspace/agentdemo/ppt_agent/ppt_repair.py#L4) 鐨?`normalize_plan(...)`
5. 鍐嶇湅 [ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py#L1716) 鐨?`assign_images(...)`
6. 鍐嶇湅 [ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py#L2012) 鐨?`render_ppt(...)`
7. 鍐嶇湅 [ppt_review.py](/E:/workspace/agentdemo/ppt_agent/ppt_review.py#L95) 鍜?[ppt_review.py](/E:/workspace/agentdemo/ppt_agent/ppt_review.py#L178)
8. 鏈€鍚庡啀鐪嬪浘鐗囧瓙绯荤粺

杩欐牱浣犱細鍏堟姄浣忛鏋讹紝鍐嶇湅缁嗚妭銆?
---

## 12. 鎬荤粨

杩欏 agent 鐨勬湰璐ㄤ笉鏄€滀竴涓敓鎴?PPT 鐨?prompt鈥濓紝鑰屾槸涓€濂楀甫鐘舵€佺鐞嗐€佸彲鎭㈠銆佸彲杩借釜銆佸彲灞€閮ㄤ慨澶嶇殑 PPT 鐢熸垚娴佹按绾裤€?
瀹冪殑鍏抽敭璁捐鐐规槸锛?
1. `RunContext` 绠¤矾寰?2. `repair_report` 绠′慨澶嶅彲杩借釜鎬?3. `plan-review + render-review` 绠¤川閲忛棴鐜?4. 鍥剧墖绱㈠紩浣跨敤 metadata + embedding锛岃€屼笉鏄彧闈犳枃浠跺悕
5. 鎵€鏈変腑闂翠骇鐗╅兘灏介噺钀界洏锛岄伩鍏嶉粦绠?
濡傛灉浣犱笅涓€姝ラ渶瑕侊紝鎴戝彲浠ョ户缁ˉ涓€鐗堚€滅湡姝ｆ寜 `ppt_agent.py` 姣?50-100 琛屼竴娈碘€濈殑鏇寸粏棰楃矑搴﹂€愭娉ㄩ噴鏂囨。銆?
