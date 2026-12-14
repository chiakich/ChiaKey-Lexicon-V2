use std::{
    collections::{HashMap, HashSet},
    env,
    fs::File,
    io::{BufRead, BufReader, BufWriter, Write},
};

mod lexicon;

mod unigram_counts;

use lexicon::{is_han, load_lexicon, segment};

fn extract(args: &[String]) -> Result<(), Box<dyn std::error::Error>> {
    let mut lexicon_path = None;
    let mut out_path = None;
    let mut min_count = 1u64;
    let mut corpora = Vec::new();
    let mut iter = args.iter();
    while let Some(arg) = iter.next() {
        match arg.as_str() {
            "--lexicon" => lexicon_path = iter.next().cloned(),
            "--out" => out_path = iter.next().cloned(),
            "--min-count" => min_count = iter.next().and_then(|v| v.parse().ok()).unwrap_or(1),
            other => corpora.push(other.to_string()),
        }
    }
    let lexicon = load_lexicon(&lexicon_path.ok_or("--lexicon required")?)?;
    let out_path = out_path.ok_or("--out required")?;
    eprintln!("lexicon words: {}", lexicon.words.len());

    // (prev, cur) -> (count, docfreq)
    let mut pairs = HashMap::<(String, String), (u64, u64)>::new();
    let mut seen_this_doc = HashSet::<(String, String)>::new();
    let mut documents = 0u64;
    let mut tokens = 0u64;
    for corpus in &corpora {
        let reader = BufReader::new(File::open(corpus)?);
        for line in reader.lines() {
            let line = line?;
            let trimmed = line.trim();
            if trimmed.is_empty() || trimmed == "#####" {
                continue;
            }
            documents += 1;
            seen_this_doc.clear();
            // split into Han runs; anything non-Han is a boundary
            let mut run = Vec::<char>::new();
            let flush = |run: &mut Vec<char>,
                             pairs: &mut HashMap<(String, String), (u64, u64)>,
                             seen: &mut HashSet<(String, String)>,
                             tokens: &mut u64| {
                if run.is_empty() {
                    return;
                }
                let words = segment(run, &lexicon);
                *tokens += words.len() as u64;
                for window in words.windows(2) {
                    let key = (window[0].clone(), window[1].clone());
                    let entry = pairs.entry(key.clone()).or_insert((0, 0));
                    entry.0 += 1;
                    if seen.insert(key) {
                        entry.1 += 1;
                    }
                }
                run.clear();
            };
            for c in trimmed.chars() {
                if is_han(c) {
                    run.push(c);
                } else {
                    flush(&mut run, &mut pairs, &mut seen_this_doc, &mut tokens);
                }
            }
            flush(&mut run, &mut pairs, &mut seen_this_doc, &mut tokens);
        }
    }

    let mut rows: Vec<_> = pairs
        .into_iter()
        .filter(|(_, (count, _))| *count >= min_count)
        .collect();
    rows.sort_by(|a, b| b.1 .0.cmp(&a.1 .0).then_with(|| a.0.cmp(&b.0)));
    let mut out = BufWriter::new(File::create(&out_path)?);
    writeln!(out, "# previous\tcurrent\tcount\tdocfreq")?;
    let mut compound = 0u64;
    for ((prev, cur), (count, docfreq)) in &rows {
        // placement rule: prev+cur forming one lexicon word belongs to unigrams
        let mut joined = prev.clone();
        joined.push_str(cur);
        let is_word = lexicon.words.contains_key(joined.as_str());
        if is_word {
            compound += 1;
        }
        writeln!(
            out,
            "{prev}\t{cur}\t{count}\t{docfreq}{}",
            if is_word { "\tcompound" } else { "" }
        )?;
    }
    eprintln!(
        "documents={documents} tokens={tokens} pairs={} compound_pairs={compound}",
        rows.len()
    );
    Ok(())
}

// One line per word trigram inside a Han run; the caller counts them with sort | uniq -c,
// because ptt-body alone has far more distinct trigrams than fit in memory.
fn trigrams(args: &[String]) -> Result<(), Box<dyn std::error::Error>> {
    let mut lexicon_path = None;
    let mut corpora = Vec::new();
    let mut iter = args.iter();
    while let Some(arg) = iter.next() {
        match arg.as_str() {
            "--lexicon" => lexicon_path = iter.next().cloned(),
            other => corpora.push(other.to_string()),
        }
    }
    let lexicon = load_lexicon(&lexicon_path.ok_or("--lexicon required")?)?;
    let stdout = std::io::stdout();
    let mut out = BufWriter::new(stdout.lock());
    let mut run = Vec::<char>::new();
    for corpus in &corpora {
        for line in BufReader::new(File::open(corpus)?).lines() {
            let line = line?;
            for c in line.trim().chars().chain(std::iter::once(' ')) {
                if is_han(c) {
                    run.push(c);
                    continue;
                }
                if run.len() >= 3 {
                    for w in segment(&run, &lexicon).windows(3) {
                        writeln!(out, "{}\t{}\t{}", w[0], w[1], w[2])?;
                    }
                }
                run.clear();
            }
        }
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = env::args().skip(1).collect();
    match args.first().map(String::as_str) {
        Some("extract") => extract(&args[1..]),
        Some("unigrams") => unigram_counts::unigrams(&args[1..]),
        Some("trigrams") => trigrams(&args[1..]),
        _ => Err("usage: chiakey-segment extract|unigrams|trigrams --lexicon FILE [--out FILE] CORPUS...".into()),
    }
}
