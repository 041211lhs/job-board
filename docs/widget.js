// 채용 위젯 (Scriptable) · 로그인 필요 없음
const DATA = "https://041211lhs.github.io/job-board/data/widget.json";
const SITE = "https://041211lhs.github.io/job-board/#alerts"; // 누르면 알림 공고 전체(마감순)
const INK = new Color("#000000"), GRAY = new Color("#8a8a8a"), RED = new Color("#c8372d"), TINT = new Color("#e7f3fb");
const fm = FileManager.local();
const cache = fm.joinPath(fm.documentsDirectory(), "job-board-cache.json");

function dday(deadline) {
  const n = new Date();
  const [y, m, d] = deadline.split("-").map(Number);
  return Math.round((new Date(y, m - 1, d) - new Date(n.getFullYear(), n.getMonth(), n.getDate())) / 86400000);
}

async function load() {
  try {
    const req = new Request(DATA + "?" + Date.now());
    const data = await req.loadJSON();
    if (!Array.isArray(data.jobs)) throw new Error("bad data");
    fm.writeString(cache, JSON.stringify(data));
    return { data, stale: false };
  } catch (e) {
    if (fm.fileExists(cache)) return { data: JSON.parse(fm.readString(cache)), stale: true };
    return { data: { jobs: [] }, stale: true };
  }
}

function build({ data, stale }, family) {
  const small = family === "small";
  const large = family === "large";
  const size = small ? 11 : 13;
  const w = new ListWidget();
  w.backgroundColor = Color.white();
  w.url = SITE;
  w.refreshAfterDate = new Date(Date.now() + 60 * 60 * 1000);
  w.setPadding(10, 10, 10, 10);
  const card = w.addStack();
  card.layoutVertically();
  card.backgroundColor = TINT;
  card.cornerRadius = 12;
  card.setPadding(9, 11, 9, 11);
  card.spacing = large ? 7 : 5;

  const jobs = data.jobs.map((j) => ({ ...j, d: dday(j.deadline) })).filter((j) => j.d >= 0).sort((a, b) => a.d - b.d);
  const head = card.addText(`채용 ${jobs.length || ""}`.trim());
  head.font = Font.boldSystemFont(size);
  head.textColor = INK;
  if (!jobs.length) {
    const t = card.addText(stale ? "불러오지 못했어요" : "진행 중인 공고 없음");
    t.font = Font.systemFont(size - 1);
    t.textColor = GRAY;
  }
  const max = large ? 10 : 4;
  for (const j of jobs.slice(0, max)) {
    const row = card.addStack();
    row.spacing = 6;
    const d = row.addText(j.d === 0 ? "오늘" : `D-${j.d}`);
    d.font = Font.boldSystemFont(size - 1);
    d.textColor = j.d <= 3 ? RED : GRAY;
    const o = row.addText(j.org);
    o.font = Font.semiboldSystemFont(size);
    o.textColor = INK;
    o.lineLimit = 1;
    if (!small) {
      const t = row.addText(j.title.replace(/^\[[^\]]*\]\s*/, "").replace(j.org, "").replace(/\s+/g, " ").trim());
      t.font = Font.systemFont(size - 1);
      t.textColor = GRAY;
      t.lineLimit = 1;
    }
    row.addSpacer();
  }
  card.addSpacer();
  if (stale && jobs.length) {
    const s = w.addText("연결이 안 돼서 이전 목록을 보여 줘요");
    s.font = Font.systemFont(9);
    s.textColor = GRAY;
  }
  return w;
}

const widget = build(await load(), config.widgetFamily || "medium");
if (config.runsInWidget) Script.setWidget(widget);
else await widget.presentMedium();
Script.complete();
