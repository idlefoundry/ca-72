//! The slot is static but the pixels live only as long as their editors.
//! A cold open holds the lock across decode so simultaneous opens share it.
//! Neither painting nor audio ever needs this lock.
use std::sync::{Arc, Mutex, Weak};

pub(super) struct Cache<T>(Mutex<Weak<T>>);

impl<T> Cache<T> {
    pub const fn new() -> Self {
        Self(Mutex::new(Weak::new()))
    }

    pub fn get(&self, decode: impl FnOnce() -> T) -> Arc<T> {
        let mut slot = self.0.lock().unwrap_or_else(|e| e.into_inner());
        slot.upgrade().unwrap_or_else(|| {
            let value = Arc::new(decode());
            *slot = Arc::downgrade(&value);
            value
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn last_editor_reclaims_the_pixels() {
        let slot = Cache::new();
        let first = slot.get(|| vec![1u8; 1024]);
        let observer = Arc::downgrade(&first);
        let second = slot.get(|| panic!("decoded twice"));
        assert!(Arc::ptr_eq(&first, &second));
        drop(first);
        assert!(observer.upgrade().is_some());
        drop(second);
        assert!(observer.upgrade().is_none());
        assert_eq!(slot.get(|| vec![2])[0], 2);
    }
}
