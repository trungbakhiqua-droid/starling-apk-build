// verity_ai_starling's rules, no game types: settings file, the `!ai`
// trigger, and the provider calls (OpenAI-compatible or Gemini).
//
// Settings live in `verity_ai_settings.json` next to the game:
//   { "provider": "openai" | "gemini" | "deepseek",
//     "api_key": "...", "oauth_token": "...",
//     "model": "...", "base_url": "..." }
// api_key and oauth_token are user-provided; nothing is hard-coded.

use std::path::Path;

#[derive(Clone, Debug)]
pub struct Settings {
    pub provider: String,
    pub api_key: String,
    pub oauth_token: String,
    pub model: String,
    pub base_url: String,
}

impl Settings {
    pub fn defaults() -> Self {
        Self {
            provider: "openai".to_owned(),
            api_key: String::new(),
            oauth_token: String::new(),
            model: String::new(),
            base_url: String::new(),
        }
    }
}

/// The question after `!ai `, when the message is an AI ask. Requires the
/// space/tab after `!ai` so `!aim` and friends are normal chat.
pub fn parse_trigger(msg: &str) -> Option<&str> {
    let t = msg.trim();
    let rest = t.strip_prefix("!ai")?;
    let rest = rest.strip_prefix(' ').or_else(|| rest.strip_prefix('\t'))?;
    let q = rest.trim();
    if q.is_empty() { None } else { Some(q) }
}

pub fn load_settings(game_dir: &Path) -> Result<Settings, String> {
    let path = game_dir.join("verity_ai_settings.json");
    let text = std::fs::read_to_string(&path)
        .map_err(|e| format!("cannot read {}: {}", path.display(), e))?;
    let v: serde_json::Value =
        serde_json::from_str(&text).map_err(|e| format!("invalid json: {}", e))?;
    let mut s = Settings::defaults();
    if let Some(p) = v.get("provider").and_then(|x| x.as_str()) { s.provider = p.to_owned(); }
    if let Some(k) = v.get("api_key").and_then(|x| x.as_str()) { s.api_key = k.to_owned(); }
    if let Some(t) = v.get("oauth_token").and_then(|x| x.as_str()) { s.oauth_token = t.to_owned(); }
    if let Some(m) = v.get("model").and_then(|x| x.as_str()) { s.model = m.to_owned(); }
    if let Some(u) = v.get("base_url").and_then(|x| x.as_str()) { s.base_url = u.to_owned(); }
    Ok(s)
}

fn default_model(provider: &str) -> &'static str {
    match provider {
        "gemini" => "gemini-2.0-flash",
        "deepseek" => "deepseek-chat",
        _ => "gpt-4o-mini",
    }
}

fn default_base_url(provider: &str) -> &'static str {
    match provider {
        "gemini" => "https://generativelanguage.googleapis.com",
        "deepseek" => "https://api.deepseek.com",
        _ => "https://api.openai.com/v1",
    }
}

/// Call the configured provider and return the assistant text.
pub fn ask(settings: &Settings, question: &str) -> Result<String, String> {
    let provider = settings.provider.to_lowercase();
    let model = if settings.model.is_empty() { default_model(&provider).to_owned() } else { settings.model.clone() };
    let base = if settings.base_url.is_empty() { default_base_url(&provider).to_owned() } else { settings.base_url.clone() };
    match provider.as_str() {
        "gemini" => ask_gemini(settings, &base, &model, question),
        _ => ask_openai_compat(settings, &base, &model, question),
    }
}

fn ask_openai_compat(settings: &Settings, base: &str, model: &str, question: &str) -> Result<String, String> {
    if settings.api_key.is_empty() && settings.oauth_token.is_empty() {
        return Err("no API key (set api_key in verity_ai_settings.json)".into());
    }
    let token = if !settings.api_key.is_empty() { &settings.api_key } else { &settings.oauth_token };
    let url = format!("{}/chat/completions", base.trim_end_matches('/'));
    let body = serde_json::json!({
        "model": model,
        "messages": [{"role": "user", "content": question}],
    });
    let resp = ureq::post(&url)
        .set("Authorization", &format!("Bearer {}", token))
        .set("Content-Type", "application/json")
        .send_string(&body.to_string())
        .map_err(|e| format!("http: {}", e))?;
    let text = resp.into_string().map_err(|e| format!("read body: {}", e))?;
    let v: serde_json::Value = serde_json::from_str(&text).map_err(|e| format!("json: {}", e))?;
    v.get("choices").and_then(|c| c.get(0))
        .and_then(|c| c.get("message")).and_then(|m| m.get("content"))
        .and_then(|s| s.as_str()).map(|s| s.to_owned())
        .ok_or_else(|| format!("no content in response: {}", text))
}

fn ask_gemini(settings: &Settings, base: &str, model: &str, question: &str) -> Result<String, String> {
    let use_key = !settings.api_key.is_empty();
    let use_oauth = !settings.oauth_token.is_empty();
    if !use_key && !use_oauth { return Err("no API key/OAuth token (set api_key or oauth_token)".into()); }
    let url = if use_key {
        format!("{}/v1beta/models/{}:generateContent?key={}", base.trim_end_matches('/'), model, urlenc(&settings.api_key))
    } else {
        format!("{}/v1beta/models/{}:generateContent", base.trim_end_matches('/'), model)
    };
    let body = serde_json::json!({
        "contents": [{"role": "user", "parts": [{"text": question}]}],
    });
    let mut req = ureq::post(&url).set("Content-Type", "application/json");
    if use_oauth {
        req = req.set("Authorization", &format!("Bearer {}", settings.oauth_token));
    }
    let resp = req.send_string(&body.to_string()).map_err(|e| format!("http: {}", e))?;
    let text = resp.into_string().map_err(|e| format!("read body: {}", e))?;
    let v: serde_json::Value = serde_json::from_str(&text).map_err(|e| format!("json: {}", e))?;
    v.get("candidates").and_then(|c| c.get(0))
        .and_then(|c| c.get("content")).and_then(|c| c.get("parts"))
        .and_then(|p| p.get(0)).and_then(|p| p.get("text"))
        .and_then(|s| s.as_str()).map(|s| s.to_owned())
        .ok_or_else(|| format!("no content in response: {}", text))
}

fn urlenc(s: &str) -> String {
    // minimal percent-encode for a query string
    let mut out = String::new();
    for c in s.chars() {
        if c.is_alphanumeric() || matches!(c, '-' | '_' | '.' | '~') { out.push(c); }
        else { for b in c.to_string().as_bytes() { out.push_str(&format!("%{:02X}", b)); } }
    }
    out
}
