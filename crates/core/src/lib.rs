//! Afterglow simulation core.
//!
//! No I/O, clocks, threads, graphics or audio: callers feed `Input` in and read state and `Event`s out.
//! Axes: +X towards the sunset, +Y up, +Z right. Heading 0 = +X, positive turns right. Metres and seconds.
pub use glam;
pub mod car;
pub mod climate;
pub mod cue;
pub mod game;
pub mod garage;
pub mod geo;
pub mod hazard;
pub mod math;
pub mod meta;
pub mod puddle;
pub mod replay;
pub mod solid;
pub mod track;
pub mod world;
pub use car::{Car, Input};
pub use climate::{Climate, Front};
pub use game::{Event, Game, Mode, Phase};
pub use track::{Region, Track, Weather};
