# Similar Image Finder  
A fast, reliable tool to detect visually similar or duplicate images in a folder.  
It uses **perceptual hashing (pHash)** to compare images, groups them by similarity, and generates a clean **HTML review interface** where you can visually inspect duplicates and create a safe delete script.

## Working
- Compute perceptual hash (pHash): A pHash captures the visual essence of an image. Similar images have low Hamming distances.
- Group by similarity: Images whose pHashes differ by ≤ threshold are grouped together.
- Build thumbnails : Thumbnails keep the HTML review fast to load.
- Generate HTML review page : 
    - Clean and interactive:
        - grouped photos
        - clickable checkboxes
        - in-browser delete-script generation

## Features
- 🔍 **Scans folders recursively** for images  
- 🧠 **Perceptual hashing (pHash)** for robust similarity detection  
- 🗂️ **Groups similar photos** (configurable similarity threshold)  
- 🖼️ **Generates thumbnails automatically**  
- 🌐 **Produces an HTML review page** showing duplicate groups  
- 🗑️ **Safe deletion flow** — select files, export a shell script (`delete-selected.sh`) instead of deleting automatically  
- ⚙️ Works with JPG, PNG, GIF, WEBP, TIFF, BMP  
- 🧱 Lightweight and dependency-minimal  

##  Usage

**Install Python dependencies if not Present**
```bash
pip install pillow imagehash tqdm
```

**Run from the Parent Folder where the file is present**
```bash
python find_similar_images.py "path/to/your/photos" --out review_output
```

### Common Options
1. --threshold N : Hamming distance threshold for similarity. (Default - 8)
2. --hash-size N : pHash size (higher = more accurate, slower). (Default - 16)
3. --skip-singletons : Hide non-duplicate images in output	(Default - off)

## Output
This Script creates a folder like

```bash
review_output/
│
├── review_similar.html   <-- open this in your browser
└── thumbs/               
```

Open HTML file in any browser

```bash
start review_output/review_similar.html   # Windows
open review_output/review_similar.html   # macOS
xdg-open review_output/review_similar.html   # Linux
```

## Deleting Duplicates Safely
Inside the HTML viewer:
1. Check the boxes next to images you wish to delete
2. Click "Create delete script"
3. It will generate a download: delete-selected.sh
4. Review it in a text editor
5. Execute manually:
    ```bash
    sh delete-selected.sh
    ```
This ensures no accidental deletions.



