//! PathChinh core.
//!
//! Finds road sections where riders who otherwise hold their line keep moving sideways.
//! The numbers match the frozen Python reference in `tests/reference/`. See `tests/parity.rs`.

pub mod bundle;
pub mod detect;
pub mod inject;
pub mod num;
pub mod ride;
pub mod screen;
pub mod slow;
pub mod synth;
pub mod table;
pub mod trajectory;
pub mod types;

pub use types::{Kind, Observation, Point, Status};

/// Everything that can go wrong while reading or analysing data.
#[derive(Debug, thiserror::Error)]
pub enum Error {
    #[error("{0}")]
    Invalid(String),
    #[error("{path}: {source}")]
    Io { path: String, source: std::io::Error },
    #[error(transparent)]
    Csv(#[from] csv::Error),
    #[error(transparent)]
    Json(#[from] serde_json::Error),
}

pub type Result<T> = std::result::Result<T, Error>;

pub(crate) fn invalid<T>(message: impl Into<String>) -> Result<T> {
    Err(Error::Invalid(message.into()))
}
