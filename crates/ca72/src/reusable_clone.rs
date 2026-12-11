/// Define DSP state whose `clone_from` reuses allocations from matching preparation.
/// Tuple fields that own storage use `@[0, 1, ...]` to clone each element in place.
/// Conditional fields use `%[condition]` so the same condition guards both clones.
macro_rules! reusable_clone {
    (
        $(#[$type_attr:meta])* $vis:vis struct $ty:ident {
            $(
                $(#[$attr:meta])* $(%[$cfg:meta])? $(@[$($index:tt),+])?
                $field_vis:vis $field:ident: $field_ty:ty,
            )*
        }
    ) => {
        $(#[$type_attr])* $vis struct $ty {
            $($(#[cfg($cfg)])? $(#[$attr])* $field_vis $field: $field_ty,)*
        }

        $crate::reusable_clone::reusable_clone!($ty { $($(#[cfg($cfg)])? $field $(($($index),+))?),* });
    };
    ($ty:ident { $($(#[$attr:meta])* $field:ident $(($($index:tt),+))?),* $(,)? }) => {
        impl Clone for $ty {
            fn clone(&self) -> Self {
                Self {
                    $($(#[$attr])* $field: self.$field.clone(),)*
                }
            }

            fn clone_from(&mut self, source: &Self) {
                $($(#[$attr])* $crate::reusable_clone::reusable_clone!(@field self, source, $field $(($($index),+))?);)*
            }
        }
    };
    (@field $dest:ident, $source:ident, $field:ident) => {
        $dest.$field.clone_from(&$source.$field)
    };
    (@field $dest:ident, $source:ident, $field:ident($($index:tt),+)) => {
        { $($dest.$field.$index.clone_from(&$source.$field.$index);)+ }
    };
}

pub(crate) use reusable_clone;
