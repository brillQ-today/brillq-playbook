"""The public Agent Skills that run.py measures with: which repositories they come from, and how they are read and laid out."""

from __future__ import annotations

import hashlib
import os
import posixpath
import re
import subprocess
from functools import partial
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote

# The repositories in the table "Official Skills" of github.com/libukai/awesome-agent-skills at 3159af9b (25 October
# 2026), each at the commit that was the head of its default branch on 30 December 2026. The table names one more,
# replicate/skills, which cannot be downloaded without an account.
OFFICIAL = {
    "ClickHouse/agent-skills": ("2ffc33593fe04ea9325a8e537b3839f6ebb7ad11", "Apache-2.0"),
    "NVIDIA/skills": ("8ddc5575d8af8bab9c21dd2641c02e559b1fd6a0", "Apache-2.0 (code), CC-BY-4.0 (text)"),
    "WordPress/agent-skills": ("e6d9f2b65f9d18c991c697423268418bf73cd498", "GPL-2.0-or-later"),
    "amd/skills": ("07048dfef0f0945bd5935cfca55bb062a5227f0e", "MIT"),
    "anthropics/skills": ("719bc4d770751e89b8937629f83a2f87bcdef070", "stated in each skill"),
    "aws/agent-toolkit-for-aws": ("aab2ced90d3e14d020b6d8924112920268eceb08", "Apache-2.0"),
    "better-auth/skills": ("20c9e88a5c007461a703f1c213572b073196113e", "none stated"),
    "black-forest-labs/skills": ("8907d515b0ac270a988ec7a239add81ee13d6cba", "MIT"),
    "browser-use/browser-use": ("fb2d8d0d31b2ad1203c291c9f304a53e833d360f", "MIT"),
    "cloudflare/skills": ("632f781b4a1f889050af7dbf70e83375135ba1ad", "Apache-2.0"),
    "databricks/databricks-agent-skills": ("2ec0d4e8041609e335cd04805504ef8a6370c6c9", "Databricks License"),
    "elastic/agent-skills": ("73360597b91126b30626295178c943d6df685795", "Apache-2.0"),
    "elevenlabs/skills": ("0b96c4747da23706eb3dcd1a305f3424417d3c10", "MIT"),
    "expo/skills": ("759923e0f388dbdab41d014a47fbf87a74bf6621", "MIT"),
    "firecrawl/cli": ("698f371569be222cd326355edb9deab8ae48a98f", "ISC"),
    "getsentry/skills": ("6bc9c0e69772c3511c424a063e78f396566927dd", "Apache-2.0"),
    "google-gemini/gemini-skills": ("f4f25e3c8b55af599231b0a00f97dfd56d031cb2", "Apache-2.0"),
    "google/skills": ("a1997c6750fd9130f05c22ec68b7e0afff743cf4", "Apache-2.0"),
    "greensock/gsap-skills": ("aed9cfd3277740755f6bfc1155c7aa645403b760", "MIT"),
    "hardhackerlabs/podwise-cli": ("a9cd161ac7878815a79354769d7d1c6a0fc99d93", "MIT"),
    "hashicorp/agent-skills": ("5e30fa5c867ba6777c37e4206babfd08049c396f", "MPL-2.0"),
    "huggingface/skills": ("a59341a672191f53d63157755606af3c3c3b2194", "Apache-2.0"),
    "kepano/obsidian-skills": ("43d0e1faa2c671b07264cfd5e2406d6f5745eba5", "MIT"),
    "langgenius/dify": ("fe362b76eb74023b5cbc5374dd74b17e13fc320f", "Apache-2.0"),
    "larksuite/cli": ("c1a2a8afdbabd612be2294feb862a0f8277203f4", "MIT"),
    "launchdarkly/agent-skills": ("e369180d1330b967043b2e742c57647cd2fd8a46", "Apache-2.0"),
    "makenotion/skills": ("10e976aa591995fd60c75ef13beba1a8aa827fcc", "MIT"),
    "marswaveai/skills": ("038a3e19a6f22a32532db28ea99360e83a6fe0a8", "MIT"),
    "microsoft/skills": ("a50fc3f32c922763fef923d8ce4623fd5badbf73", "MIT"),
    "mongodb/agent-skills": ("8ac2ad547e92e29c2c4e4ceb692088a214e14967", "Apache-2.0"),
    "openai/skills": ("49f948faa9258a0c61caceaf225e179651397431", "stated in each skill"),
    "posit-dev/skills": ("2cacc6651c71834cdfa2055be63642c743669c2a", "MIT"),
    "redis/agent-skills": ("74708dab4b3f81a9845803c3f642a4f7d443af69", "MIT"),
    "remotion-dev/skills": ("82b4a2d87e24bab5384976b91a8aa2ed3da4162a", "Remotion License"),
    "sanity-io/agent-toolkit": ("535d0f7f665131857b25ade4747bb648e00355b3", "MIT"),
    "slidevjs/slidev": ("57995a7fab3b67df632154fa31133a716317d9ee", "MIT"),
    "stripe/ai": ("335fe82ee80360ef58431ed621446dcc5ecad105", "MIT"),
    "supabase/agent-skills": ("c9be0e931b7930f7d02126d04774d904c381e7d7", "MIT"),
    "vercel-labs/agent-browser": ("e461e8e92fc8b90d1952259f52b0351045ee6594", "Apache-2.0"),
    "vercel-labs/agent-skills": ("18e8440f8e9eebe072fe1617bf19af957e942a97", "MIT"),
    "wandb/skills": ("064b014443828a75dd52f90f441e7731d3519252", "Apache-2.0"),
    "wpsnote/wpsnote-skills": ("f67bd6aeb678ce23ebee18d05d22649ae2483c78", "MIT"),
}

# The repositories in the table "Featured Skills" of the same list, at the heads of 1 January 2027. The table names one
# more, iamzhihuix/skills-manage, which could not be downloaded; shikaijiaoyu/awesome-agent-skills holds no skill.
COMMUNITY = {
    "JimLiu/baoyu-skills": ("bf1ff076e25f8da4a339eb1c8cf03361fea5ea4c", "MIT"),
    "K-Dense-AI/claude-scientific-skills": ("cf1d86a151032053f89089b79f24642240b754cb", "MIT"),
    "cclank/news-aggregator-skill": ("ab8735b017f3676efe65c34d3c50cb852c37e477", "MIT, stated in its README"),
    "cloudai-x/threejs-skills": ("9dd1234d3a3bbc23be6d0d46bce63c2962b940c6", "MIT"),
    "coreyhaines31/marketingskills": ("47035bbd89c1b472dc54c011189d234d68e9c234", "MIT"),
    "czlonkowski/n8n-skills": ("f370a6c7085e52ed9749c53820ff495584ecfbf2", "MIT, parts Apache-2.0"),
    "dontbesilent2025/dbskill": ("d102fa09dabe5cb7f547c8bf7918c6d6e727cd12", "all rights reserved"),
    "earthtojake/text-to-cad": ("825a155b1671101006e07857d8d7e95758cc1b39", "MIT"),
    "garrytan/gstack": ("2ba27bf7ca1f8080967450e82dbaea8662d4f2ca", "MIT"),
    "geekjourneyx/md2wechat-skill": ("16090eb24a6b96471a07a8d3a6aee4d72b78741e", "md2wechat Source Available License"),
    "huangserva/skill-prompt-generator": ("e9512498402f6625300f42b9633d907a28dda126", "MIT, stated in its README"),
    "kangarooking/cangjie-skill": ("9ebc23b8733eca03b62d61e455a0dd1493828d1c", "MIT"),
    "nextlevelbuilder/ui-ux-pro-max-skill": ("662ee36deaf157f173ec1a0cd791f0540965ce0f", "MIT"),
    "obra/superpowers": ("522986dabe61efd8bee711a6ffe30df679cf6195", "MIT"),
    "op7418/guizang-ppt-skill": ("93d21bf4a73a851907a6eb00acbf30618236667a", "AGPL-3.0"),
    "shikaijiaoyu/awesome-agent-skills": ("3159af9b36eda650e6e4e7ac7ff8bd59f24f4983", "none stated"),
    "tanweai/pua": ("e6e6cd237ad17750d179674bff52f8184abea8fd", "MIT, stated in its README"),
    "teng-lin/notebooklm-py": ("60efd08da19fd2facb6bef41d28248f836ff9d0c", "MIT"),
    "tt-a1i/archify": ("8eac8a23ad43c1747da7ded807f40b9cecac1c3a", "Apache-2.0, parts MIT"),
    "yetone/native-feel-skill": ("9bd88c6378e1a80a4da165f3ee7bebb761a74945", "MIT"),
}

OUTSIDE = re.compile(r"(?:\.\./)+[^\s)>`\"'#\]]+")  # a path that leaves the folder of a skill


class Skill(NamedTuple):
    name: str  # owner/repository/folder
    place: str  # the folder, from the root of the repository; "" for a repository that is one skill
    text: str  # the contents of SKILL.md

    @property
    def folder(self) -> str:
        return posixpath.basename(self.name)

    def below(self, root: Path) -> Path:
        return root.joinpath(*self.name.split("/")[:2], self.place)


Files = dict[str, "bytes | str | None"]  # path: the contents, the target of a link, or nothing for a folder


def git(folder: Path, *args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(["git", "-C", str(folder), "-c", "gc.auto=0", *args], input=data, check=True,
                          stdout=subprocess.PIPE).stdout


def repository(folder: Path, name: str, commit: str) -> Path:
    """A clone that holds one commit with its folders, but not the contents of the files."""
    if not (folder / "complete").exists():
        folder.mkdir(parents=True, exist_ok=True)
        git(folder, "init", "-q", "--bare")
        git(folder, "config", "remote.origin.promisor", "true")
        git(folder, "config", "remote.origin.partialclonefilter", "blob:none")
        git(folder, "config", "remote.origin.url", f"https://github.com/{name}")
        git(folder, "fetch", "-q", "--depth", "1", "--no-tags", "--filter=blob:none", "origin", commit)
        (folder / "complete").touch()
    return folder


def read_objects(folder: Path, wanted: list[str]) -> dict[str, bytes]:
    """The contents of git objects by id."""
    out = git(folder, "cat-file", "--batch", data="".join(f"{oid}\n" for oid in wanted).encode())
    found, at = {}, 0
    for oid in wanted:
        end = out.index(b"\n", at)
        size = int(out[at:end].split()[-1])
        found[oid] = out[end + 1:end + 1 + size]
        at = end + 1 + size + 1
    return found


def load(cache: Path, repositories: dict[str, tuple[str, str]]) -> tuple[list[Skill], dict[str, Files], dict]:
    """The skills, and for each repository the files to lay out. A skill is a folder with a SKILL.md; the same
    contents in a folder of the same name count once. Only SKILL.md, evals/evals.json and links are downloaded; all
    other files are laid out empty, because only their names matter here."""
    skills: list[Skill] = []
    layout: dict[str, Files] = {}
    seen: set[tuple[str, str]] = set()
    counts = {"repositories": len(repositories), "folders with a SKILL.md": 0, "different skills": 0, "of these, with evals/evals.json": 0}
    for name, (commit, _) in repositories.items():
        folder = repository(cache / name.replace("/", "__"), name, commit)
        trees, blobs, links = {"": git(folder, "rev-parse", f"{commit}^{{tree}}").decode().strip()}, {}, set()
        for row in filter(None, git(folder, "ls-tree", "-r", "-t", "-z", commit).decode("utf-8", "replace").split("\0")):
            (mode, kind, oid), path = row.split("\t", 1)[0].split(), row.split("\t", 1)[1]
            {"tree": trees, "blob": blobs}.get(kind, {})[path] = oid
            if mode == "120000":
                links.add(path)
        places = sorted(posixpath.dirname(path) for path in blobs if posixpath.basename(path) == "SKILL.md" and path not in links)
        own = []
        for place in places:
            if (key := (trees[place], posixpath.basename(place or name))) not in seen:
                seen.add(key)
                own.append(place)
        inside = {path for path in blobs if parents(path, set(places))}
        wanted = {path: blobs[path] for path in inside if path in links}
        wanted |= {path: blobs[path] for place in own for path in map(partial(posixpath.join, place), ("SKILL.md", "evals/evals.json"))
                   if path in inside and path not in links}
        if not (folder / "files").exists():
            git(folder, "-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "--no-tags", "--no-write-fetch-head",
                "--filter=blob:none", "--stdin", "origin", data="".join(f"{oid}\n" for oid in sorted(set(wanted.values()))).encode())
            (folder / "files").touch()
        contents = read_objects(folder, sorted(set(wanted.values())))
        files: Files = {path: contents[wanted[path]].decode() if path in links else contents[wanted[path]] if path in wanted else b""
                        for path in inside}
        beside = {posixpath.join(posixpath.dirname(path), str(files[path])) for path in inside & links}
        for place in own:
            text = contents[wanted[posixpath.join(place, "SKILL.md")]].decode("utf-8", "replace")
            skills.append(Skill(posixpath.join(name, place).rstrip("/"), place, text))
            beside |= {posixpath.join(place, unquote(path)) for path in OUTSIDE.findall(text)}
            counts["of these, with evals/evals.json"] += posixpath.join(place, "evals/evals.json") in inside
        for path in map(posixpath.normpath, beside):  # what links and texts name outside the folders of the skills
            if path in trees:
                files.setdefault(path, None)
                files |= {other: b"" for other in blobs if other.startswith(path + "/") and other not in files}
            elif path in blobs:
                files.setdefault(path, b"")
        layout[name] = files
        counts["folders with a SKILL.md"] += len(places)
    counts["different skills"] = len(skills)
    return skills, layout, counts


def parents(path: str, places: set[str]) -> list[str]:
    """The folders of skills that a path lies in."""
    parts = path.split("/")
    return [place for at in range(len(parts)) if (place := "/".join(parts[:at])) in places]


def lay_out(root: Path, layout: dict[str, Files]) -> None:
    for name, files in layout.items():
        base = root / name
        (base / ".git").mkdir(parents=True)  # the skills lie in a repository
        for path, content in files.items():
            (base / path if content is None else (base / path).parent).mkdir(parents=True, exist_ok=True)
            if isinstance(content, str):
                os.symlink(content, base / path)
            elif content is not None:
                (base / path).write_bytes(content)


def half(name: str) -> str:
    return "development" if hashlib.sha256(name.encode()).digest()[0] % 2 == 0 else "held out"
