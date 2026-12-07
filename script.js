// script.js: the two things on these pages that need JavaScript.
// In JavaScript, lines starting with // are comments, like <!-- --> in HTML and /* */ in CSS.


// 1. The Copy buttons.
//    Each button names the box it copies: data-copy="the box's id".

for (const button of document.querySelectorAll(".copy-button")) {
  button.addEventListener("click", function () {
    const box = document.getElementById(button.dataset.copy);
    navigator.clipboard.writeText(box.textContent);   // put the box's text on the clipboard

    button.textContent = "Copied";
    button.classList.add("copied");

    setTimeout(function () {    // 2000 milliseconds later, back to normal
      button.textContent = "Copy";
      button.classList.remove("copied");
    }, 2000);
  });
}


// 2. Fill the script boxes from the files next to this page.
//    Each box names its file: data-file="maya_to_fbx.py".

async function loadFile(box) {
  try {
    const response = await fetch(box.dataset.file);   // ask for the file, and wait for it
    if (!response.ok) throw new Error(response.status);
    box.textContent = await response.text();
    showComments(box);
  } catch (error) {
    if (box.textContent.trim() !== "Loading…") return;   // the script is already typed out in the page: keep it
    // Couldn't show it here (for example, a page opened from your disk): link to the file instead
    const link = document.createElement("a");
    link.href = box.dataset.file;
    link.textContent = "open " + box.dataset.file;
    link.style.color = "inherit";
    box.textContent = "Couldn't show the script here: ";
    box.append(link);
  }
}

// Color the comments (# to the end of a line) so they stand apart from the commands.
// A # inside quotes or right after $ (like "$#") isn't a comment, so only a # at the start
// of a line or after a space counts.
function showComments(box) {
  const lines = box.textContent.split("\n");
  box.textContent = "";
  lines.forEach(function (line, i) {
    const at = line.search(/(^|\s)#(?!!)/);
    const start = at < 0 ? -1 : line.indexOf("#", at);
    if (start < 0 || /["']/.test(line.slice(0, start).replace(/"[^"]*"|'[^']*'/g, "")) ) {
      box.append(line);
    } else {
      box.append(line.slice(0, start));
      const comment = document.createElement("span");
      comment.className = "comment";
      comment.textContent = line.slice(start);
      box.append(comment);
    }
    if (i < lines.length - 1) box.append("\n");
  });
}

for (const box of document.querySelectorAll(".load-file")) {
  showComments(box);     // the copy typed into the page, right away
  loadFile(box);         // then the newest copy of the file, if the page is online
}


// 3. The red parts of a command are yours to type in.
//    Click one, type your own name, then press Copy: it copies what you typed.
//    Boxes that ask for the same thing (your folder's name) fill in together,
//    and Chrome remembers what you typed for next time.

for (const part of document.querySelectorAll("mark.change")) {
  const field = part.dataset.field;

  try {
    const saved = localStorage.getItem("change-" + field);
    if (saved) part.textContent = saved;
  } catch (error) {}

  part.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {    // Return finishes typing instead of starting a new line
      event.preventDefault();
      part.blur();
    }
  });

  part.addEventListener("input", function () {
    const text = part.textContent;
    for (const other of document.querySelectorAll('mark.change[data-field="' + field + '"]')) {
      if (other !== part) other.textContent = text;
    }
    try { localStorage.setItem("change-" + field, text); } catch (error) {}
  });
}


// 4. A link to something folded away (like #textures) opens the fold, so you see what it points to

function openTarget() {
  const target = location.hash && document.querySelector(location.hash);
  if (target && target.tagName === "DETAILS") target.open = true;
}

openTarget();                                         // when the page opens with #textures in its address
window.addEventListener("hashchange", openTarget);   // and when you click a link to it
