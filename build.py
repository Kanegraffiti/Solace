"""Render the current Solace Markdown from a local checkout: python build.py /path/to/Solace"""
from pathlib import Path
from html import escape
import posixpath
import re
import subprocess
import sys
from urllib.parse import urlsplit, urlunsplit
from markdown_it import MarkdownIt

src=Path(sys.argv[1]).resolve()
out=Path(__file__).resolve().parent/'docs'
out.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','-C',str(src),'rev-parse','HEAD'],text=True).strip()
repo='https://github.com/Kanegraffiti/Solace'
groups={
'Get started':{'install':'Installation & updates','user_guide':'First session','termux_setup':'Android & Termux','linux_setup':'Linux setup','offline-install':'Offline installation'},
'Use Solace':{'cli_reference':'CLI reference','overview':'Local data & privacy','model-free-use':'Use without a model','settings':'Settings','voice_training':'Conversation import','bash_fluency_benchmark':'Device benchmark'},
'Build & release':{'developer_guide':'Developer guide','pypi-release':'PyPI release guide'}}
titles={k:v for group in groups.values() for k,v in group.items()}
titles.update({'index':'Documentation','project-readme':'Project README'})
pages={k:f'{k}.html' for k in titles}
md=MarkdownIt('commonmark',{'linkify':True,'html':False}).enable(['table','strikethrough','linkify'])
hero="""<section class="hero"><p class="eyebrow"><span></span> THE SOLACE HANDBOOK</p>
<h1>Your terminal.<br><em>Your own space.</em></h1>
<p class="intro">A local-first workspace for journaling, code, spreadsheets and files. Start in minutes, even on Android. No model download required.</p>
<div class="buttons"><a class="primary" href="install.html">Install Solace <span aria-hidden="true">↗</span></a><a class="secondary" href="cli_reference.html">Browse commands</a></div>
<div class="terminal"><div class="termbar"><i></i><i></i><i></i><span>QUICK START</span></div><pre><code>pipx install kanegraffiti-solace
solace</code></pre><a href="termux_setup.html">On Android? Use the Termux instructions →</a></div></section>
<section class="start"><p class="eyebrow">FIND YOUR STARTING POINT</p><h2 id="explore">Explore the handbook</h2><div class="cards">
<a href="user_guide.html"><span>01 / START</span><strong>First session</strong><p>Save a note, find it again, then try an Excel or file task.</p></a>
<a href="model-free-use.html"><span>02 / PRIVACY</span><strong>Use Solace offline</strong><p>What runs without a model and what stays on your device.</p></a>
<a href="cli_reference.html"><span>03 / REFERENCE</span><strong>Find a command</strong><p>Syntax, examples and what each command reads, writes or runs.</p></a>
<a href="offline-install.html"><span>04 / PORTABLE</span><strong>Install from a USB drive</strong><p>Prepare an offline kit matched to the target platform and Python version.</p></a>
</div></section>"""
def shell(key, content, toc):
    nav=''.join('<div class="nav-group"><p>'+label+'</p>'+''.join(
        f'<a href="{pages[k]}"'+(' aria-current="page"' if key==k else '')+'>'+escape(v)+'</a>' for k,v in entries.items())+'</div>' for label,entries in groups.items())
    nav='<a class="home-link" href="./"'+(' aria-current="page"' if key=='index' else '')+'>Overview</a>'+nav
    innav='<nav class="jump" aria-label="On this page"><p>ON THIS PAGE</p>'+''.join(
        f'<a href="#{escape(slug)}">{escape(title)}</a>' for slug,title in toc)+'</nav>' if toc else ''
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="The Solace handbook: installation, Termux, offline workflows and CLI reference.">
<title>{escape(titles[key])} · Solace</title><link rel="icon" href="mark.svg" type="image/svg+xml"><link rel="stylesheet" href="style.css"></head>
<body><a class="skip" href="#main">Skip to content</a>
<header class="top"><div><a class="brand" href="./"><img src="mark.svg" width="34" height="34" alt="">Solace <span>DOCS</span></a>
<a class="source" href="{repo}">GitHub <span aria-hidden="true">↗</span></a></div></header>
<div class="layout"><nav class="side" aria-label="Documentation">{nav}</nav>
<main id="main" tabindex="-1" class="{'landing' if key=='index' else 'reading'}">{content}
<footer><p>Solace is open source under the MIT license. This handbook tracks the repository; check your installed version before trying newer commands.</p><a href="{repo}/tree/{commit}/docs">Documentation source</a> <span aria-hidden="true">·</span> <a href="https://pypi.org/project/kanegraffiti-solace/">PyPI</a> <span aria-hidden="true">·</span> <a href="#main">Back to top ↑</a></footer></main>{innav}</div></body></html>'''
def render(source, path):
    tokens=md.parse(source)
    used={}
    toc=[]
    def rewrite(link):
        bits=urlsplit(link)
        if bits.scheme or bits.netloc or not bits.path:
            return link
        rel=posixpath.normpath(posixpath.join(posixpath.dirname(path),bits.path))
        if rel=='README.md':
            dest='project-readme.html'
        elif rel=='docs/README.md':
            dest='./'
        elif rel.startswith('docs/') and Path(rel).stem in titles and rel.endswith('.md'):
            dest=pages[Path(rel).stem]
        else:
            dest=f'{repo}/blob/{commit}/{rel}'
        return dest+('#'+bits.fragment if bits.fragment else '')
    for i,token in enumerate(tokens):
        if token.type=='heading_open':
            title=tokens[i+1].content
            clean=re.sub(r'[`*_]','',title).lower()
            base=re.sub(r'[^\w\- ]','',clean).replace(' ','-')
            n=used.get(base,0)
            used[base]=n+1
            slug=f'{base}-{n}' if n else base
            token.attrSet('id',slug)
            if token.tag=='h2':
                toc.append((slug,re.sub(r'[`*_]','',title)))
        for child in token.children or []:
            field='href' if child.type=='link_open' else 'src' if child.type=='image' else None
            if field and child.attrGet(field):
                child.attrSet(field,rewrite(child.attrGet(field)))
    return md.renderer.render(tokens,md.options,{}),toc

(out/'index.html').write_text(shell('index',hero,[]))
readme=(src/'README.md').read_text()
for key in titles:
    if key=='index': continue
    if key=='install':
        install=readme[readme.index('## Requirements'):readme.index('## Startup mini-manual')]
        source='# Installation & updates\n\nChoose PyPI for most computers or the checkout installer for Android. For a machine without internet, see [offline installation](docs/offline-install.md).\n\n'+install
        path='README.md'
    elif key=='project-readme':
        source=readme
        path='README.md'
    else:
        path=f'docs/{key}.md'
        source=(src/path).read_text()
    content,toc=render(source,path)
    (out/pages[key]).write_text(shell(key,'<p class="eyebrow">SOLACE HANDBOOK</p>'+content,toc))
(out/'.nojekyll').touch()
