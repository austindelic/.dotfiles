import json
import sys

from common import apply, arg, repo, save, state, toml

spec = toml(repo / ".mise/v2/theme.toml")


def luminance(hexcode):
    def linear(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return sum(
        w * linear(int(hexcode[i : i + 2], 16) / 255)
        for i, w in [(1, 0.2126), (3, 0.7152), (5, 0.0722)]
    )


def contrast(a, b):
    lo, hi = sorted([luminance(a), luminance(b)])
    return (hi + 0.05) / (lo + 0.05)


def bundle(name):
    c = spec[name]
    bg, fg, accent = c["paper"], c["ink"], c["accent"]
    font = spec["font"]
    size = spec["size"]
    style = f'background:{bg};color:{fg};font:16px "{font}",monospace;padding:32px'
    return {
        "ghostty.conf": f"background = {bg}\nforeground = {fg}\ncursor-color = {accent}\nfont-family = {font}\nfont-size = {size}\n",
        "zed.json": json.dumps(
            {"theme": c["zed"], "buffer_font_family": font, "buffer_font_size": size}
        ),
        "nvim.lua": f'vim.o.background = "{name}"\nvim.cmd.colorscheme("gruvbox")\n',
        "zellij.kdl": f'theme "gruvbox-{name}"\n',
        "yazi.toml": f'[mgr]\ncwd = {{ fg = "{accent}" }}\n[status]\nsep_left = {{ open = "", close = "" }}\n',
        "fzf.zsh": f'export FZF_DEFAULT_OPTS="$FZF_DEFAULT_OPTS --color=bg:{bg},fg:{fg},hl:{accent}"\n',
        "btop.theme": f'theme[main_bg]="{bg}"\ntheme[main_fg]="{fg}"\ntheme[hi_fg]="{accent}"\n',
        "diff.gitconfig": f'[color "diff"]\n    old = "{c["remove"]}"\n    new = "{c["add"]}"\n',
        "preview.html": f'<!doctype html><meta charset="utf-8"><main style=\'{style}\'><strong style="color:{accent}">◆ dots</strong>  ~/studio<br>› mise run test<br><span style="color:{c["add"]}">✓ All checks passed</span><br><span style="color:{c["remove"]}">− removed line</span></main>',
    }


def main():
    action, name = arg("action", "list"), arg("name", "dark")
    if action == "list":
        print("dark light")
        return
    if action not in ("preview", "use") or name not in ("light", "dark"):
        sys.exit("Choose preview or use and dark or light")
    c = spec[name]
    for key in ["ink", "accent", "add", "remove"]:
        score = contrast(c[key], c["paper"])
        print(key, c[key], round(score, 2))
        if score < 4.5:
            sys.exit("Insufficient contrast")
    print(len(list((repo / "wallpapers" / name).glob("*"))), "optional wallpapers")
    for file, data in bundle(name).items():
        print(file, data if action == "preview" else "")
        if apply and action == "use":
            save(state / "theme" / file, data)


if __name__ == "__main__":
    main()
