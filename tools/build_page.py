import html, re
t = open("template.html").read()
fig = open("wiring_figure.html").read(); css = open("wiring_css.txt").read()
a = t.index('<figure class="wd">'); b = t.index('</figure>', a) + len('</figure>')
t = t[:a] + fig + t[b:]
a = t.index('.wd{margin:20px 0 8px}'); b = t.index('</style>', a)
t = t[:a] + css + "\n" + t[b:]
open("template.html", "w").write(t)
main = html.escape(open("modular/araTrain_Main/araTrain_Main.ino").read(), quote=False)
snd = html.escape(open("modular/araTrain_Sound/araTrain_Sound.ino").read(), quote=False)
out = t.replace("{{MAIN}}", main).replace("{{SOUND}}", snd)
open("araTrain-Controller.html", "w").write(out)
open("modular/araTrain-Controller.html", "w").write(out)
print(len(out))
