# Portfolio maintenance

- Homepage: `index.html`; course assignments: `work1.html` through `work9.html`; shared style: `course.css`.
- Preserve all existing text, pink palette, image positions and original image files. Assignment image links open the original full-resolution files.
- Homepage hero and first image on assignments 1–7 load eagerly with high priority; remaining images use native lazy loading and asynchronous decoding.
- `scripts/optimize-images.py` generates WebP previews in `optimized/` from existing referenced local images (maximum 2400 px, quality 90) and accessible public Google Drive thumbnails. It only changes `img src` after successfully validating the preview; original links remain intact. Run with Python 3 and Pillow installed. Review `optimized/report.json` and verify website image display before publishing.
- Google Drive links and originals are retained if a thumbnail cannot be obtained. Do not delete original images.
