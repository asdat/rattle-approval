// Offline simulation. The fixture provides both trusted policy and events.
include!("build/approval.rs");
use std::{
    collections::BTreeMap,
    io::{self, BufRead},
};

struct Request {
    action: u64,
    author: u64,
    reviewers: [u64; 2],
    expiry: u64,
    state: [u64; 4],
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut store = BTreeMap::<u64, Request>::new();
    for line in io::stdin().lock().lines() {
        let line = line?;
        let mut words = line.split('#').next().unwrap().split_whitespace();
        let Some(cmd) = words.next() else { continue };
        let values = words
            .map(str::parse::<u64>)
            .collect::<Result<Vec<_>, _>>()?;
        match (cmd, values.as_slice()) {
            ("open", &[id, action, author, ra, rb, start, expiry]) => {
                if store.contains_key(&id) {
                    return Err("duplicate request ID".into());
                }
                store.insert(
                    id,
                    Request {
                        action,
                        author,
                        reviewers: [ra, rb],
                        expiry,
                        state: [0, 0, 0, start],
                    },
                );
            }
            ("vote" | "veto" | "use", &[key, id, target, actor, now]) => {
                let req = store.get_mut(&key).ok_or("unknown request")?;
                let kind = match cmd {
                    "vote" => 1,
                    "veto" => 2,
                    "use" => 3,
                    _ => unreachable!(),
                };
                let [a, b, closed, last] = req.state;
                let [ra, rb] = req.reviewers;
                let (x, y, reason, stamp, status) = step(
                    key, req.action, req.author, ra, rb, req.expiry, a, b, closed, last, id,
                    target, actor, now, kind,
                );
                req.state = [x, y, reason, stamp];
                let decision = match status {
                    0 => "DENY",
                    1 => "VOTED",
                    2 => "VETOED",
                    3 => "PERMIT",
                    _ => unreachable!(),
                };
                println!(
                    "{key} t={now} actor={actor} {cmd} {decision} votes={x},{y} closed={reason} last={stamp}"
                );
            }
            _ => return Err("expected open, vote, veto or use with the documented fields".into()),
        }
    }
    Ok(())
}
