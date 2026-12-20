import glob, pymupdf
for f in glob.glob("../data/uploads/*.pdf"):
    print("FILE", f)
    with pymupdf.open(f) as doc:
        for page in doc:
            for lk in page.get_links():
                print(repr(page.get_textbox(lk["from"]).strip()), "->", lk.get("uri"))
