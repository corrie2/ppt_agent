# Bug Archive Log

Archived bug reports are appended here with timestamps for traceability.

## [2026-03-06 18:08:39]
# Bug Inbox

Paste the latest error reports here (one or more).

Suggested format:
- Time:

- Command:

- Raw error:

- Expected behavior:

- Extra context:

- Full context锛?
    ```powershell
    Traceback (most recent call last):
      File "E:\workspace\agentdemo\ppt_agent\ppt_agent.py", line 1164, in <module>
        main()
        ~~~~^^
      File "E:\workspace\agentdemo\ppt_agent\ppt_agent.py", line 1095, in main
        raw = build_plan_with_llm(
            title=args.title,
        ...<7 lines>...
            improvement_feedback=feedback,
        )
      File "E:\workspace\agentdemo\ppt_agent\ppt_agent.py", line 483, in build_plan_with_llm
        return call_llm_json(api_key, base_url, model, system_prompt, user_prompt)
      File "E:\workspace\agentdemo\ppt_agent\ppt_agent.py", line 280, in call_llm_json
        completion = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            response_format={"type": "json_object"},
        )
      File "E:\workspace\agentdemo\.venv\Lib\site-packages\openai\_utils\_utils.py", line 286, in wrapper
        return func(*args, **kwargs)
      File "E:\workspace\agentdemo\.venv\Lib\site-packages\openai\resources\chat\completions\completions.py", line 1192, in create
        return self._post(
               ~~~~~~~~~~^
            "/chat/completions",
            ^^^^^^^^^^^^^^^^^^^^
        ...<47 lines>...
            stream_cls=Stream[ChatCompletionChunk],
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        )
        ^
      File "E:\workspace\agentdemo\.venv\Lib\site-packages\openai\_base_client.py", line 1294, in post
        return cast(ResponseT, self.request(cast_to, opts, stream=stream, stream_cls=stream_cls))
                               ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
      File "E:\workspace\agentdemo\.venv\Lib\site-packages\openai\_base_client.py", line 1067, in request
        raise self._make_status_error_from_response(err.response) from None
    openai.InternalServerError: <html>
    <head><title>504 Gateway Time-out</title></head>                                                                                                                                    
    <body bgcolor="white">                                                                                                                                                              
    <center><h1>504 Gateway Time-out</h1></center>                                                                                                                                      
    <hr><center>alb</center>                                                                                                                                                            
    </body>                                                                                                                                                                             
    </html>     
    ```

    


### Fix Summary (Added 2026-03-06)
- Root cause:
  - Upstream LLM request hit transient server timeout (`504 Gateway Time-out`) and the request path had no retry recovery.
- Code changes:
  - Added transient-error retry with exponential backoff in `call_llm_json(...)`.
  - Added request timeout guard to LLM calls.
  - Kept `responses.create(...)` primary path and chat-completions JSON fallback.
- Files touched:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/log.md`
  - `ppt_agent/history.md`
- Verification:
  - `ppt_agent.py` syntax parse check passed.

## [2026-03-07 15:03:43]
### Report
```powershell
[AUTH] Available API key env vars:
  1. KIMI_API_KEY
  2. DEEPSEEK_API_KEY
  3. GEMINI_API_KEY
Select env API key by number (press Enter to skip): 1
[AUTH] Use API key from environment: KIMI_API_KEY
[WEB-IMAGE] No supplemental web images downloaded.
[LLM] transient error on attempt 1/4; retry in 2s. error=Request timed out.
[LLM] transient error on attempt 2/4; retry in 4s. error=Request timed out.
[LLM] transient error on attempt 3/4; retry in 8s. error=Request timed out.
Traceback (most recent call last):
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpx\_transports\default.py", line 101, in map_httpcore_exceptions
    yield
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpx\_transports\default.py", line 250, in handle_request
    resp = self._pool.handle_request(req)
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpcore\_sync\connection_pool.py", line 256, in handle_request
    raise exc from None
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpcore\_sync\connection_pool.py", line 236, in handle_request
    response = connection.handle_request(
        pool_request.request
    )
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpcore\_sync\http_proxy.py", line 343, in handle_request
    return self._connection.handle_request(request)
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpcore\_sync\http11.py", line 136, in handle_request
    raise exc
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpcore\_sync\http11.py", line 106, in handle_request
    ) = self._receive_response_headers(**kwargs)
        ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpcore\_sync\http11.py", line 177, in _receive_response_headers
    event = self._receive_event(timeout=timeout)
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpcore\_sync\http11.py", line 217, in _receive_event
    data = self._network_stream.read(
        self.READ_NUM_BYTES, timeout=timeout
    )
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpcore\_backends\sync.py", line 126, in read
    with map_exceptions(exc_map):
         ~~~~~~~~~~~~~~^^^^^^^^^
  File "E:\anaconda\Lib\contextlib.py", line 162, in __exit__
    self.gen.throw(value)
    ~~~~~~~~~~~~~~^^^^^^^
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpcore\_exceptions.py", line 14, in map_exceptions
    raise to_exc(exc) from exc
httpcore.ReadTimeout: The read operation timed out

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\openai\_base_client.py", line 1002, in request
    response = self._client.send(
        request,
        stream=stream or self._should_stream_response_body(request=request),
        **kwargs,
    )
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpx\_client.py", line 914, in send
    response = self._send_handling_auth(
        request,
    ...<2 lines>...
        history=[],
    )
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpx\_client.py", line 942, in _send_handling_auth
    response = self._send_handling_redirects(
        request,
        follow_redirects=follow_redirects,
        history=history,
    )
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpx\_client.py", line 979, in _send_handling_redirects
    response = self._send_single_request(request)
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpx\_client.py", line 1014, in _send_single_request
    response = transport.handle_request(request)
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpx\_transports\default.py", line 249, in handle_request
    with map_httpcore_exceptions():
         ~~~~~~~~~~~~~~~~~~~~~~~^^
  File "E:\anaconda\Lib\contextlib.py", line 162, in __exit__
    self.gen.throw(value)
    ~~~~~~~~~~~~~~^^^^^^^
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\httpx\_transports\default.py", line 118, in map_httpcore_exceptions
    raise mapped_exc(message) from exc
httpx.ReadTimeout: The read operation timed out

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "E:\workspace\agentdemo\ppt_agent\ppt_agent.py", line 1217, in <module>
    main()
    ~~~~^^
  File "E:\workspace\agentdemo\ppt_agent\ppt_agent.py", line 1147, in main
    raw = build_plan_with_llm(
        title=args.title,
    ...<7 lines>...
        improvement_feedback=feedback,
    )
  File "E:\workspace\agentdemo\ppt_agent\ppt_agent.py", line 525, in build_plan_with_llm
    return call_llm_json(api_key, base_url, model, system_prompt, user_prompt)
  File "E:\workspace\agentdemo\ppt_agent\ppt_agent.py", line 308, in call_llm_json
    completion = client.chat.completions.create(
        model=model,
    ...<2 lines>...
        timeout=LLM_REQUEST_TIMEOUT_SEC,
    )
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\openai\_utils\_utils.py", line 286, in wrapper
    return func(*args, **kwargs)
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\openai\resources\chat\completions\completions.py", line 1192, in create
    return self._post(
           ~~~~~~~~~~^
        "/chat/completions",
        ^^^^^^^^^^^^^^^^^^^^
    ...<47 lines>...
        stream_cls=Stream[ChatCompletionChunk],
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\openai\_base_client.py", line 1294, in post
    return cast(ResponseT, self.request(cast_to, opts, stream=stream, stream_cls=stream_cls))
                           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "E:\workspace\agentdemo\.venv\Lib\site-packages\openai\_base_client.py", line 1020, in request
    raise APITimeoutError(request=request) from err
openai.APITimeoutError: Request timed out.
```



### Fix Summary
# Bug Fix Summary (Agent Write)

- Root cause:
  - Transient LLM timeout errors (`httpx.ReadTimeout` / `openai.APITimeoutError`) could still terminate the run after retries because timeout/retry budget was fixed and too low for unstable networks.
- Code changes:
  - Added CLI args `--llm-max-retries` (default 6) and `--llm-timeout-sec` (default 180).
  - Updated `call_llm_json(...)` to accept per-call retry/timeout settings and emit clearer exhausted-retry error hints.
  - Passed these settings into both plan generation and quality evaluation paths.
- Files touched:
  - ppt_agent/ppt_agent.py
  - ppt_agent/README.md
  - ppt_agent/logic.md
  - ppt_agent/skill.md
  - ppt_agent/skill_zh.md
  - ppt_agent/history.md
  - ppt_agent/log.md
- Verification:
  - `ppt_agent.py` AST parse check passed.


## Sync Note (2026-03-09, Web Image Search Source Priority Update)
- When web image search is enabled, runtime now prefers Bing image search first.
- If Bing images are insufficient/unavailable, runtime automatically falls back to Wikimedia.
- CLI help is synced: `--allow-web-images` now states "prefer Bing, fallback to Wikimedia".

## Sync Note (2026-03-09, Paper-Content-Driven Web Image Query Update)
- Web image search queries are now derived from paper content, not only title/file name.
- Runtime extracts high-frequency paper keywords and combines them with paper stem to build query candidates.
- Query list is printed at runtime for traceability before fetching images.
- Bing remains the preferred source; Wikimedia is fallback when Bing results are insufficient.

## Sync Note (2026-03-10, Review Module Split)
- Split review functionality out of `ppt_agent.py` into new `ppt_review.py`.
- `ppt_agent.py` now calls `ppt_review` for:
  - plan summary generation,
  - render summary generation,
  - `plan-review` evaluation,
  - `render-review` evaluation.
- Main generation flow behavior is preserved while review logic is centralized in `ppt_review.py`.

## Sync Note (2026-03-10, End-to-End Reliability Hardening)
- `image_create.py` LLM calls now include transient retry, engine-overloaded extra retry, and timeout fallback retry.
- `ppt_agent.py` image insertion now auto-converts unsupported/actual-WEBP images to PNG cache before pptx rendering.
- `call_llm_json(...)` retryable-error markers now include WinError 10054/ReadError and JSON decode failures.
- End-to-end run completed through generation + rendering + plan-review + render-review.

## Sync Note (2026-03-10, Kimi Test Model Preference)
- When provider is `kimi` and `--model` is not explicitly set, runtime now defaults to `kimi-k2.5` for tests.
- Existing alias mapping is reused (`kimi-k2.5` -> `kimi-k2-0905-preview`) to ensure compatibility.

