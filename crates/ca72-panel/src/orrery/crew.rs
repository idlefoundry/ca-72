//! A few persistent UI threads that share the Brass Orrery's frames. A job owns
//! its stripe of pixels and an `Arc` of the read-only sheets, so nothing is
//! borrowed across threads. The movement that owns the crew joins it when
//! dropped, so no worker outlives the editor or the loaded plug-in. Audio
//! threads never wait on it.
use std::sync::{Arc, mpsc};
use std::thread::JoinHandle;

type Job = Box<dyn FnOnce() + Send>;

pub(crate) type Work<B> = Arc<dyn Fn(usize, &mut B) + Send + Sync>;

pub(crate) struct Crew {
    jobs: Vec<mpsc::Sender<Job>>,
    threads: Vec<JoinHandle<()>>,
}

impl Crew {
    /// `lanes` threads share a frame: the caller and `lanes - 1` workers.
    pub fn new(lanes: usize) -> Self {
        let mut crew = Self {
            jobs: Vec::new(),
            threads: Vec::new(),
        };
        for n in 1..lanes {
            let (tx, rx) = mpsc::channel::<Job>();
            let Ok(thread) = std::thread::Builder::new()
                .name(format!("ca72-orrery-{n}"))
                .spawn(move || {
                    for job in rx {
                        job();
                    }
                })
            else {
                break;
            };
            crew.jobs.push(tx);
            crew.threads.push(thread);
        }
        crew
    }

    pub fn lanes(&self) -> usize {
        self.jobs.len() + 1
    }

    /// `work` on every buffer: the first on the calling thread, the rest on the
    /// crew. The buffers come back in their order once all are done.
    pub fn run<B: Send + 'static>(&self, buffers: Vec<B>, work: &Work<B>) -> Vec<B> {
        let count = buffers.len();
        let (done, back) = mpsc::channel();
        let mut buffers = buffers.into_iter().enumerate();
        let first = buffers.next();
        for (i, mut b) in buffers {
            let (work, done) = (Arc::clone(work), done.clone());
            let job: Job = Box::new(move || {
                work(i, &mut b);
                let _ = done.send((i, b));
            });
            match self.jobs.get((i - 1) % self.jobs.len().max(1)) {
                // A worker that has gone away hands its job back to run here.
                Some(tx) => {
                    if let Err(mpsc::SendError(job)) = tx.send(job) {
                        job();
                    }
                }
                None => job(),
            }
        }
        let mut out: Vec<Option<B>> = std::iter::repeat_with(|| None).take(count).collect();
        if let Some((i, mut b)) = first {
            work(i, &mut b);
            out[i] = Some(b);
        }
        drop(done);
        for (i, b) in back {
            out[i] = Some(b);
        }
        out.into_iter()
            .map(|b| b.expect("orrery worker panicked"))
            .collect()
    }
}

impl Drop for Crew {
    fn drop(&mut self) {
        self.jobs.clear();
        for t in self.threads.drain(..) {
            let _ = t.join();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn crew_keeps_its_threads_and_returns_every_stripe_in_order() {
        let crew = Crew::new(4);
        assert_eq!(crew.lanes(), 4);
        let names = Arc::new(std::sync::Mutex::new(std::collections::BTreeSet::new()));
        let seen = Arc::clone(&names);
        let work: Work<Vec<usize>> = Arc::new(move |i, b: &mut Vec<usize>| {
            b.iter_mut().for_each(|v| *v += i);
            let me = std::thread::current().name().map(str::to_owned);
            seen.lock().unwrap().insert(me);
        });
        for _ in 0..200 {
            let out = crew.run(vec![vec![10; 3]; 4], &work);
            assert_eq!(out, (0..4).map(|i| vec![10 + i; 3]).collect::<Vec<_>>());
        }
        // The caller and the same three workers every time: no thread per frame.
        assert_eq!(names.lock().unwrap().len(), 4);
        drop(crew);
    }
}
