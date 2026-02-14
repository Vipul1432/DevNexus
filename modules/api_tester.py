"""
API Tester — expert-level HTTP client with params, body types, env vars,
saved requests, response assertions, and cURL export.
"""

import time
import json
import urllib.parse
import streamlit as st
import requests
from requests.auth import HTTPBasicAuth

from utils.ui_components import two_column_layout, page_header, status_badge_html, metric_row, inject_global_css
from utils.helpers import sanitize_header_key, sanitize_header_value

METHODS = ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"]
BODY_TYPES = ["None", "JSON", "Form (x-www-form-urlencoded)", "Raw (text)"]
AUTH_TYPES = ["None", "Bearer Token", "Basic Auth", "API Key (Header)"]

# Status text for common codes
STATUS_TEXT = {
    200: "OK", 201: "Created", 204: "No Content", 400: "Bad Request", 401: "Unauthorized",
    403: "Forbidden", 404: "Not Found", 405: "Method Not Allowed", 422: "Unprocessable Entity",
    500: "Internal Server Error", 502: "Bad Gateway", 503: "Service Unavailable",
}


def _get_history():
    if "api_history" not in st.session_state:
        st.session_state["api_history"] = []
    return st.session_state["api_history"]


def _get_saved_requests():
    if "api_saved" not in st.session_state:
        st.session_state["api_saved"] = []
    return st.session_state["api_saved"]


def _resolve_vars(text: str, env_vars: dict) -> str:
    """Replace {{key}} with env_vars[key]."""
    if not text or not env_vars:
        return text or ""
    res = text
    for k, v in env_vars.items():
        if k and v is not None:
            res = res.replace("{{" + str(k).strip() + "}}", str(v).strip())
    return res


def _build_url(base: str, params: list[tuple[str, str]]) -> str:
    """Append query params to URL."""
    base = (base or "").strip()
    if not base:
        return ""
    pairs = [(k.strip(), v.strip()) for k, v in params if k and k.strip()]
    if not pairs:
        return base
    parsed = urllib.parse.urlparse(base)
    existing = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    combined = existing + [(k, v) for k, v in pairs]
    new_query = urllib.parse.urlencode(combined)
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))


def _build_headers(custom: dict, auth_type: str, bearer: str, api_key_name: str, api_key_val: str) -> dict:
    out = dict(custom)
    if auth_type == "Bearer Token" and bearer:
        out["Authorization"] = f"Bearer {bearer}"
    elif auth_type == "API Key (Header)" and api_key_name and api_key_val:
        out[sanitize_header_key(api_key_name)] = sanitize_header_value(api_key_val)
    return out


def _build_auth(auth_type: str, user: str, password: str):
    if auth_type == "Basic Auth" and (user or password):
        return HTTPBasicAuth(user or "", password or "")
    return None


def _run_tests(status: int, elapsed_ms: float, resp_headers: dict, body_text: str, body_json: any) -> list[dict]:
    """Run built-in assertions; return list of {name, passed, message}."""
    results = []
    # Status 2xx
    results.append({
        "name": "Status is success (2xx)",
        "passed": 200 <= status < 300,
        "message": f"Expected 2xx, got {status}",
    })
    # Response time < 5s
    results.append({
        "name": "Response time < 5000 ms",
        "passed": elapsed_ms < 5000,
        "message": f"Got {elapsed_ms:.0f} ms",
    })
    # Content-Type if JSON body
    ct = (resp_headers.get("Content-Type") or "").lower()
    if body_json is not None:
        results.append({
            "name": "Content-Type is JSON",
            "passed": "application/json" in ct,
            "message": ct or "No Content-Type",
        })
    return results


def _to_curl(method: str, url: str, headers: dict, body: str = None) -> str:
    parts = ["curl", "-X", method, urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=")]
    for k, v in headers.items():
        parts.append("-H")
        parts.append(f"'{k}: {v}'")
    if body and method in ("POST", "PUT", "PATCH"):
        parts.append("-d")
        parts.append(f"'{body.replace(chr(39), chr(39) + chr(92) + chr(39))}'")
    return " \\\n  ".join(parts)


def render_api_tester():
    inject_global_css()
    page_header(
        "🌐",
        "API Tester",
        "Expert-level REST client: params, headers, body types, env vars, saved requests, and response tests.",
        "REST",
    )

    history = _get_history()
    saved_list = _get_saved_requests()

    col1, col2 = two_column_layout(0.46)

    with col1:
        # --- Method + URL bar ---
        c_method, c_spacer = st.columns([0.3, 0.7])
        with c_method:
            method = st.selectbox("Method", METHODS, index=0, key="api_method")
        url = st.text_input("URL", placeholder="https://{{base_url}}/api/v1/users", key="api_url")

        # --- Request builder tabs ---
        tab_params, tab_headers, tab_body, tab_auth = st.tabs(["Params", "Headers", "Body", "Auth"])

        with tab_params:
            st.caption("Query string parameters (added to URL)")
            num_params = st.number_input("Rows", min_value=0, max_value=15, value=2, key="api_nparams")
            query_params = []
            for i in range(int(num_params)):
                c1, c2 = st.columns(2)
                with c1:
                    pk = st.text_input("Key", key=f"qkey_{i}", placeholder="page")
                with c2:
                    pv = st.text_input("Value", key=f"qval_{i}", placeholder="1")
                if pk:
                    query_params.append((pk.strip(), (pv or "").strip()))
            env_vars = {}
            st.caption("Environment variables (use {{name}} in URL and body)")
            num_env = st.number_input("Env rows", min_value=0, max_value=10, value=2, key="api_nenv")
            for i in range(int(num_env)):
                e1, e2 = st.columns(2)
                with e1:
                    ek = st.text_input("Variable", key=f"env_k_{i}", placeholder="base_url")
                with e2:
                    ev = st.text_input("Value", key=f"env_v_{i}", placeholder="https://api.example.com")
                if ek:
                    env_vars[ek.strip()] = (ev or "").strip()

        with tab_headers:
            num_headers = st.number_input("Header rows", min_value=0, max_value=15, value=2, key="api_nheaders")
            headers = {}
            for i in range(int(num_headers)):
                c1, c2 = st.columns(2)
                with c1:
                    hk = st.text_input("Header", key=f"hkey_{i}", placeholder="Content-Type")
                with c2:
                    hv = st.text_input("Value", key=f"hval_{i}", placeholder="application/json")
                if hk:
                    sk = sanitize_header_key(hk)
                    if sk:
                        headers[sk] = sanitize_header_value(hv or "")

        with tab_body:
            body_type = st.selectbox("Body type", BODY_TYPES, key="api_body_type")
            raw_body = ""
            form_body = []
            if body_type == "JSON":
                raw_body = st.text_area("JSON body", height=160, placeholder='{"key": "value"}', key="api_body_json")
            elif body_type == "Form (x-www-form-urlencoded)":
                nform = st.number_input("Form fields", min_value=1, max_value=12, value=3, key="api_nform")
                for i in range(int(nform)):
                    f1, f2 = st.columns(2)
                    with f1:
                        fk = st.text_input("Field", key=f"form_k_{i}", placeholder="username")
                    with f2:
                        fv = st.text_input("Value", key=f"form_v_{i}", placeholder="admin")
                    if fk:
                        form_body.append((fk.strip(), (fv or "").strip()))
            elif body_type == "Raw (text)":
                raw_body = st.text_area("Raw body", height=120, key="api_body_raw")

        with tab_auth:
            auth_type = st.selectbox("Auth type", AUTH_TYPES, key="api_auth_type")
            bearer_token = st.text_input("Bearer token", type="password", key="api_bearer", disabled=auth_type != "Bearer Token")
            basic_user = st.text_input("Basic username", key="api_basic_user", disabled=auth_type != "Basic Auth")
            basic_pass = st.text_input("Basic password", type="password", key="api_basic_pass", disabled=auth_type != "Basic Auth")
            api_key_name = st.text_input("API Key header", placeholder="X-API-Key", key="api_key_name", disabled=auth_type != "API Key (Header)")
            api_key_value = st.text_input("API Key value", type="password", key="api_key_value", disabled=auth_type != "API Key (Header)")

        # Resolve env in bearer/api_key for {{token}}
        if bearer_token:
            bearer_token = _resolve_vars(bearer_token, env_vars)
        if api_key_value:
            api_key_value = _resolve_vars(api_key_value, env_vars)

        req_name = st.text_input("Request name (optional, for saving)", placeholder="Get users", key="api_req_name")
        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            send_clicked = st.button("Send", type="primary", use_container_width=True)
        with btn_col2:
            save_clicked = st.button("Save request", use_container_width=True)

        if save_clicked and req_name and req_name.strip():
            payload = {
                "name": req_name.strip(),
                "method": method,
                "url": url,
                "params": query_params,
                "headers": headers,
                "body_type": body_type,
                "body_json": raw_body if body_type == "JSON" else "",
                "body_raw": raw_body if body_type == "Raw (text)" else "",
                "form_body": form_body,
                "auth_type": auth_type,
            }
            # Dedupe by name
            st.session_state["api_saved"] = [p for p in saved_list if p.get("name") != payload["name"]] + [payload]
            st.success(f"Saved «{payload['name']}»")
            st.rerun()

        # Load saved
        load_choice = "— Load saved —"
        if saved_list:
            load_names = ["— Load saved —"] + [s.get("name", "?") for s in saved_list]
            load_choice = st.selectbox("Load saved request", load_names, key="api_load_saved")
            del_saved = st.selectbox("Delete saved", ["— Keep —"] + [s.get("name", "?") for s in saved_list], key="api_del_saved")
            if del_saved != "— Keep —" and st.button("Remove saved", key="api_do_del"):
                st.session_state["api_saved"] = [s for s in saved_list if s.get("name") != del_saved]
                st.session_state["api_loaded_name"] = None
                st.rerun()
            if load_choice != "— Load saved —" and st.session_state.get("api_loaded_name") != load_choice:
                for s in saved_list:
                    if s.get("name") == load_choice:
                        st.session_state["api_method"] = s.get("method", "GET")
                        st.session_state["api_url"] = s.get("url", "")
                        st.session_state["api_req_name"] = s.get("name", "")
                        st.session_state["api_body_type"] = s.get("body_type", "None")
                        st.session_state["api_body_json"] = s.get("body_json", "")
                        st.session_state["api_body_raw"] = s.get("body_raw", "")
                        st.session_state["api_auth_type"] = s.get("auth_type", "None")
                        params = s.get("params") or []
                        headers_list = list((s.get("headers") or {}).items())
                        st.session_state["api_nparams"] = max(2, min(15, len(params) or 2))
                        st.session_state["api_nheaders"] = max(2, min(15, len(headers_list) or 2))
                        for i, (pk, pv) in enumerate(params[:15]):
                            st.session_state[f"qkey_{i}"] = pk
                            st.session_state[f"qval_{i}"] = pv
                        for i, (hk, hv) in enumerate(headers_list[:15]):
                            st.session_state[f"hkey_{i}"] = hk
                            st.session_state[f"hval_{i}"] = hv
                        form_body_saved = s.get("form_body") or []
                        if form_body_saved:
                            nform = len(form_body_saved)
                            st.session_state["api_nform"] = max(1, min(12, nform))
                            for i, (fk, fv) in enumerate(form_body_saved[:12]):
                                st.session_state[f"form_k_{i}"] = fk
                                st.session_state[f"form_v_{i}"] = fv
                        st.session_state["api_loaded_name"] = load_choice
                        st.rerun()
                        break
        if history:
            if st.button("Clear history", key="api_clear_hist"):
                st.session_state["api_history"] = []
                st.rerun()

    with col2:
        if send_clicked:
            base_url = _resolve_vars(url, env_vars)
            full_url = _build_url(base_url, query_params)
            if not full_url or not full_url.strip():
                st.error("Enter a URL.")
            else:
                with st.spinner("Sending..."):
                    try:
                        req_headers = _build_headers(headers, auth_type, bearer_token, api_key_name, api_key_value)
                        auth = _build_auth(auth_type, basic_user, basic_pass)
                        kwargs = {"timeout": 30, "headers": req_headers, "auth": auth}

                        if method in ("POST", "PUT", "PATCH"):
                            if body_type == "JSON" and raw_body and raw_body.strip():
                                try:
                                    kwargs["json"] = json.loads(_resolve_vars(raw_body, env_vars))
                                except json.JSONDecodeError:
                                    kwargs["data"] = _resolve_vars(raw_body, env_vars)
                            elif body_type == "Form (x-www-form-urlencoded)" and form_body:
                                kwargs["data"] = dict(form_body)
                            elif body_type == "Raw (text)" and raw_body:
                                kwargs["data"] = _resolve_vars(raw_body, env_vars)

                        start = time.perf_counter()
                        resp = requests.request(method, full_url.strip(), **kwargs)
                        elapsed_ms = (time.perf_counter() - start) * 1000
                        size = len(resp.content)

                        history.insert(0, {
                            "method": method,
                            "url": full_url[:90] + ("..." if len(full_url) > 90 else ""),
                            "status": resp.status_code,
                            "time_ms": round(elapsed_ms),
                        })
                        while len(history) > 25:
                            history.pop()

                        status_text = STATUS_TEXT.get(resp.status_code, resp.reason or "Unknown")
                        st.markdown(status_badge_html(resp.status_code), unsafe_allow_html=True)
                        st.caption(f" {status_text}")

                        # Custom metric layout to avoid truncation
                        m1, m2, m3 = st.columns(3)
                        m1.metric("Status", str(resp.status_code))
                        m2.metric("Time", f"{elapsed_ms:.0f} ms")
                        m3.metric("Size", f"{size:,} B")

                        try:
                            body_json = resp.json()
                            body_text = resp.text
                        except Exception:
                            body_json = None
                            body_text = resp.text

                        # Tabs: Body | Headers | Cookies | Tests | cURL
                        tab_body_r, tab_hdr_r, tab_cookies, tab_tests, tab_curl = st.tabs(["Body", "Headers", "Cookies", "Tests", "cURL"])

                        with tab_body_r:
                            sub_pretty, sub_raw = st.tabs(["Pretty", "Raw"])
                            with sub_pretty:
                                if body_json is not None:
                                    st.json(body_json)
                                else:
                                    st.code(body_text, language="text")
                            with sub_raw:
                                st.code(body_text if body_text else "(empty)", language="text")
                            st.download_button("Download response", data=body_text or "", file_name="response.json" if body_json else "response.txt", mime="application/json" if body_json else "text/plain", key="dl_resp")

                        with tab_hdr_r:
                            for k, v in resp.headers.items():
                                st.code(f"{k}: {v}", language="text")

                        with tab_cookies:
                            if "Set-Cookie" in resp.headers:
                                st.code(resp.headers["Set-Cookie"], language="text")
                            else:
                                st.caption("No Set-Cookie in response.")

                        with tab_tests:
                            tests = _run_tests(resp.status_code, elapsed_ms, dict(resp.headers), body_text, body_json)
                            for t in tests:
                                icon = "✅" if t["passed"] else "❌"
                                st.markdown(f"{icon} **{t['name']}** — {t['message']}")

                        with tab_curl:
                            body_for_curl = None
                            if method in ("POST", "PUT", "PATCH"):
                                if body_type == "JSON" and raw_body:
                                    body_for_curl = _resolve_vars(raw_body, env_vars)
                                elif body_type == "Form (x-www-form-urlencoded)" and form_body:
                                    body_for_curl = urllib.parse.urlencode({k: v for k, v in form_body})
                                elif body_type == "Raw (text)" and raw_body:
                                    body_for_curl = _resolve_vars(raw_body, env_vars)
                            curl_cmd = _to_curl(method, full_url.strip(), req_headers, body_for_curl)
                            st.code(curl_cmd, language="bash")
                            st.download_button("Download .sh", data=curl_cmd, file_name="request.sh", mime="text/plain", key="curl_dl")

                    except requests.exceptions.RequestException as e:
                        st.error(f"Request failed: {e}")
        else:
            if history:
                with st.expander("History", expanded=False):
                    for h in history[:12]:
                        st.caption(f"**{h['method']}** {h['url']} → **{h['status']}** ({h['time_ms']} ms)")
            
            from utils.ui_helpers import render_lottie_empty_state
            render_lottie_empty_state(
                "https://assets6.lottiefiles.com/packages/lf20_tijy90l5.json",
                "Ready to Test?",
                "Set URL, params, headers, and body then click <b>Send</b>.<br>Use <b>Params</b> for query string, <b>Body</b> for JSON/form."
            )
