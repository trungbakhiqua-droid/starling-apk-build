// ClientGame::native_client_chat HEAD (cancellable): `!ai <question>` is not
// sent; a thread asks the configured provider and pushes the answer onto the
// reply queue. Other messages are sent as usual.
fn ai_send(
    game: &mut crate::game::ClientGame<'_>,
    player_id: i32,
    player_uuid: u128,
    original_message: &str,
    message: &mut String,
    cancel: &mut bool,
) -> ::core::ops::ControlFlow<()> {
    let _ = (player_id, player_uuid);
    let question = match crate::game::verity_ai::parse_trigger(original_message) {
        Some(q) => q.to_owned(),
        None => return ::core::ops::ControlFlow::Continue(()),
    };
    {
        let mut inflight = crate::game::verity_ai_native::IN_FLIGHT.lock().unwrap();
        if inflight.iter().any(|q| *q == question) {
            return ::core::ops::ControlFlow::Break(()); // this ask is already in flight
        }
        inflight.push(question.clone());
    }
    *cancel = true;
    let _ = message;
    let settings = match crate::game::verity_ai::load_settings(&crate::game::ClientGame::game_dir(game)) {
        Ok(s) => s,
        Err(e) => {
            crate::game::verity_ai_native::REPLIES
                .lock()
                .unwrap()
                .push(format!("verity_ai: {}", e));
            return ::core::ops::ControlFlow::Break(());
        }
    };
    let q = question;
    std::thread::spawn(move || {
        let line = match crate::game::verity_ai::ask(&settings, &q) {
            Ok(answer) => format!("verity_ai: {}", answer),
            Err(e) => format!("verity_ai: {}", e),
        };
        crate::game::verity_ai_native::REPLIES.lock().unwrap().push(line);
        crate::game::verity_ai_native::IN_FLIGHT
            .lock()
            .unwrap()
            .retain(|x| *x != q);
    });
    ::core::ops::ControlFlow::Break(())
}
