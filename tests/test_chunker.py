from mira.chunker import chunk_text


def test_short_text_is_one_chunk():
    text = "# heading\n\nshort body.\n"
    chunks = chunk_text(text, target_tokens=512)
    assert len(chunks) == 1
    assert chunks[0].text.strip().startswith("# heading")


def test_paragraph_boundary_respected():
    paras = ["paragraph " + str(i) + " " + ("word " * 200) for i in range(4)]
    text = "\n\n".join(paras)
    chunks = chunk_text(text, target_tokens=200)
    # Each ~200-token paragraph becomes its own chunk; never split mid-paragraph.
    assert len(chunks) == 4
    for c in chunks:
        assert "\n\n" not in c.text.strip("\n").strip()


def test_heading_rides_with_following_paragraph():
    text = "# heading line\n\nfollowing paragraph content here.\n"
    chunks = chunk_text(text, target_tokens=512)
    assert chunks[0].text.startswith("# heading line")
    assert "following paragraph" in chunks[0].text


def test_chunk_index_is_zero_based_and_contiguous():
    text = ("para " + ("w " * 300) + "\n\n") * 5
    chunks = chunk_text(text, target_tokens=300)
    assert [c.index for c in chunks] == list(range(len(chunks)))


def test_empty_text_yields_no_chunks():
    assert chunk_text("", target_tokens=512) == []
    assert chunk_text("   \n  \n", target_tokens=512) == []
