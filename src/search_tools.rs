use crate::table_transposition::TranspositionTable;
use std::sync::{Arc, atomic::AtomicBool};
pub struct SearchTools {
    pub tt : TranspositionTable,
    pub timeover : Arc<AtomicBool>,
    /// Meilleur coup racine trouvé pendant l'itération en cours (utilisable si
    /// l'itération est interrompue par le temps).
    pub root_best : u64,
}

impl SearchTools {
    pub fn new(tt : TranspositionTable, timeover : Arc<AtomicBool>) -> SearchTools {
        SearchTools {
            tt,
            timeover,
            root_best: 0,
        }
    }
}