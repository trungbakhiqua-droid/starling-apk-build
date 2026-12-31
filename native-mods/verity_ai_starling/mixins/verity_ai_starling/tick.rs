// ClientGame::native_client_tick_post HEAD: append pending AI replies as
// system chat lines, once they have arrived.
use sunrise_game_data::text::Text;

pub fn ai_tick(game: &mut crate::game::ClientGame<'_>) {
    let mut pending = crate::game::verity_ai_native::REPLIES.lock().unwrap();
    let lines: Vec<String> = pending.drain(..).collect();
    drop(pending);
    for line in lines {
        game.client_system_message(Text::literal(line));
    }
}
