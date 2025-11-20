#!/usr/bin/env python3
"""
find_similar_images.py
Scan a folder for visually similar images using perceptual hashing (pHash).
Generates an HTML review page with grouped similar images and a delete script creator.

Usage:
    python find_similar_images.py /path/to/photos --out out_review --threshold 8

"""

import os
import sys
import argparse
from PIL import Image
import imagehash
from collections import defaultdict
from tqdm import tqdm
import shutil
import html
import math

SUPPORTED_EXTS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.tif', '.tiff', '.bmp'}

def iter_image_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        for fn in filenames:
            _, ext = os.path.splitext(fn)
            if ext.lower() in SUPPORTED_EXTS:
                yield os.path.join(dirpath, fn)

def compute_hash(path, hash_size=16):
    try:
        with Image.open(path) as img:
            # Convert to RGB to avoid palette issues
            return imagehash.phash(img, hash_size=hash_size)
    except Exception as e:
        return None

def hamming(a, b):
    return (a - b)

def group_hashes(paths_and_hashes, threshold):
    """
    Simple greedy clustering:
    - iterate through items, assign to first cluster whose rep is within threshold,
      otherwise start a new cluster.
    This is fast and practical for photo cleanup.
    """
    clusters = []
    reps = []  # representative hash for each cluster
    for path, h in paths_and_hashes:
        if h is None:
            continue
        placed = False
        for i, rep in enumerate(reps):
            if hamming(h, rep) <= threshold:
                clusters[i].append((path, h))
                placed = True
                break
        if not placed:
            reps.append(h)
            clusters.append([(path, h)])
    return clusters

def make_thumbnail(infile, outfile, size=(240,240)):
    try:
        with Image.open(infile) as im:
            im.thumbnail(size)
            im.save(outfile, quality=85)
            return True
    except Exception as e:
        return False

def sanitize_filename(s):
    return "".join(c if c.isalnum() or c in "._- " else "_" for c in s)

def write_html(out_dir, clusters, thumbs_dir, stats):
    html_path = os.path.join(out_dir, "review_similar.html")
    with open(html_path, "w", encoding="utf8") as f:
        f.write("<!doctype html>\n<html><head><meta charset='utf-8'>\n")
        f.write("<title>Review similar images</title>\n")
        f.write("<style>\n")
        f.write("body{font-family: Arial, Helvetica, sans-serif; padding: 16px}\n")
        f.write(".group{border:1px solid #ddd; padding:10px; margin:10px 0}\n")
        f.write(".thumb{display:inline-block; margin:6px; text-align:center}\n")
        f.write("img{display:block; max-width:240px; max-height:240px}\n")
        f.write(".meta{font-size:12px; color:#444}\n")
        f.write(".controls{position:fixed; right:20px; top:20px; background:#fff; padding:10px; border:1px solid #ccc}\n")
        f.write("</style>\n")
        f.write("</head><body>\n")
        f.write(f"<h1>Review similar images</h1>\n")
        f.write("<div class='controls'>\n")
        f.write("<button onclick='selectAll()'>Select all</button> ")
        f.write("<button onclick='clearAll()'>Clear all</button><br><br>\n")
        f.write("<button onclick='createDeleteScript()'>Create delete script</button>\n")
        f.write("<div id='msg' style='margin-top:8px;color:#a00'></div>\n")
        f.write("</div>\n")
        f.write(f"<p>Scanned: {stats['scanned']} images. Clusters: {len(clusters)}. Groups with >1 item: {stats['multi_count']}.</p>\n")

        f.write("<form id='mainform'>\n")
        group_id = 0
        for cluster in clusters:
            if len(cluster) <= 1:
                # optionally you can skip singletons; we include them but visually smaller
                cls = "group"
            else:
                cls = "group"
            f.write(f"<div class='{cls}'>\n")
            f.write(f"<strong>Group {group_id} — {len(cluster)} item(s)</strong>\n")
            f.write("<div>\n")
            for path, h in cluster:
                thumb = os.path.join("thumbs", sanitize_filename(path.replace(os.sep, "_")) + ".jpg")
                rel_thumb = os.path.relpath(os.path.join(thumbs_dir, os.path.basename(thumb)), out_dir)
                # but we stored thumbs in thumbs_dir root with sanitized basename
                thumb_basename = os.path.basename(thumb)
                rel_thumb = os.path.join("thumbs", thumb_basename)
                f.write("<div class='thumb'>\n")
                f.write(f"<img src='{html.escape(rel_thumb)}' alt='thumb'>\n")
                f.write(f"<div class='meta'><input type='checkbox' name='delete' value=\"{html.escape(path)}\"> {html.escape(os.path.basename(path))}<br>{h}</div>\n")
                f.write("</div>\n")
            f.write("</div>\n")
            f.write("</div>\n")
            group_id += 1
        f.write("</form>\n")

        # JS to collect checked items and write a script via data: URI
        f.write("<script>\n")
        f.write("function selectAll(){document.querySelectorAll(\"input[name='delete']\").forEach(cb=>cb.checked=true)}\n")
        f.write("function clearAll(){document.querySelectorAll(\"input[name='delete']\").forEach(cb=>cb.checked=false)}\n")
        f.write("function createDeleteScript(){\n")
        f.write("  const checked = Array.from(document.querySelectorAll(\"input[name='delete']:checked\")).map(cb=>cb.value);\n")
        f.write("  if(checked.length===0){document.getElementById('msg').innerText='No files selected'; return}\n")
        f.write("  let script = '#!/bin/sh\\n\\n# Generated delete script — review before running\\n';\n")
        f.write("  checked.forEach(p => { script += 'rm -v ' + JSON.stringify(p) + '\\n'; });\n")
        f.write("  const blob = new Blob([script], {type: 'text/x-sh'});\n")
        f.write("  const url = URL.createObjectURL(blob);\n")
        f.write("  const a = document.createElement('a'); a.href = url; a.download = 'delete-selected.sh'; a.textContent='Download delete-selected.sh';\n")
        f.write("  const msg = document.getElementById('msg'); msg.innerHTML=''; msg.appendChild(a);\n")
        f.write("}\n")
        f.write("</script>\n")

        f.write("</body></html>\n")
    return html_path

def main():
    p = argparse.ArgumentParser(description="Find visually similar images and generate review HTML")
    p.add_argument("root", help="Folder to scan")
    p.add_argument("--out", default="similar_review", help="Output folder for review (created)")
    p.add_argument("--threshold", type=int, default=8, help="Hamming distance threshold (lower = stricter). Default 8")
    p.add_argument("--hash-size", type=int, default=16, help="Hash size for pHash (bigger=more precise, slower). Default 16")
    p.add_argument("--skip-singletons", action="store_true", help="If set, don't show single-image clusters in the HTML")
    args = p.parse_args()

    root = args.root
    out_dir = args.out
    threshold = args.threshold
    hash_size = args.hash_size

    if not os.path.isdir(root):
        print("root folder not found:", root)
        sys.exit(1)

    os.makedirs(out_dir, exist_ok=True)
    thumbs_dir = os.path.join(out_dir, "thumbs")
    if os.path.exists(thumbs_dir):
        shutil.rmtree(thumbs_dir)
    os.makedirs(thumbs_dir, exist_ok=True)

    files = list(iter_image_files(root))
    print(f"Found {len(files)} image files. Computing hashes...")
    paths_and_hashes = []
    for path in tqdm(files):
        h = compute_hash(path, hash_size=hash_size)
        if h is None:
            print("Warning: failed to process", path)
            continue
        # store
        paths_and_hashes.append((path, h))
        # create thumbnail
        thumb_name = sanitize_filename(path.replace(os.sep, "_")) + ".jpg"
        thumb_path = os.path.join(thumbs_dir, thumb_name)
        make_thumbnail(path, thumb_path)

    clusters = group_hashes(paths_and_hashes, threshold=threshold)
    # optionally filter singletons
    if args.skip_singletons:
        clusters = [c for c in clusters if len(c) > 1]

    multi_count = sum(1 for c in clusters if len(c) > 1)
    stats = {'scanned': len(paths_and_hashes), 'multi_count': multi_count}
    html_path = write_html(out_dir, clusters, thumbs_dir, stats)
    print("Done. Open the HTML file to review:")
    print(os.path.abspath(html_path))
    print("When you press 'Create delete script' and download it, review the script and run `sh delete-selected.sh` to delete files.")

if __name__ == "__main__":
    main()
