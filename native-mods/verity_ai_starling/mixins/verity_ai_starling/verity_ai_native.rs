// Shared state between `send.rs` (an `!ai` send is cancelled and a request
// is spawned) and `tick.rs` (the reply is shown once it arrives).
use std::sync::Mutex;

pub static REPLIES: Mutex<Vec<String>> = Mutex::new(Vec::new());
pub static IN_FLIGHT: Mutex<Vec<String>> = Mutex::new(Vec::new());
