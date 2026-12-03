// script.js: the three things on this page that need JavaScript.
// In JavaScript, lines starting with // are comments, like <!-- --> in HTML and /* */ in CSS.


// 1. The "Use the Terminal" / "Use the menus" switch.
//    Clicking a button adds or removes the class "menus-mode" on <body>.
//    style.css then hides one way of working and shows the other.

const terminalButton = document.getElementById("terminal-button");
const menusButton = document.getElementById("menus-button");

if (terminalButton && menusButton) {   // only on pages that have the switch (not ar.html)
  terminalButton.addEventListener("click", function () {
    document.body.classList.remove("menus-mode");
    terminalButton.classList.add("selected");
    menusButton.classList.remove("selected");
  });

  menusButton.addEventListener("click", function () {
    document.body.classList.add("menus-mode");
    menusButton.classList.add("selected");
    terminalButton.classList.remove("selected");
  });
}


// 2. The Copy buttons.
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


// 3. Fill the two script boxes from the .py files next to this page.
//    Each box names its file: data-file="maya_to_fbx.py".

async function loadFile(box) {
  try {
    const response = await fetch(box.dataset.file);   // ask for the file, and wait for it
    box.textContent = await response.text();
  } catch (error) {
    box.textContent = "Couldn't load " + box.dataset.file + ". Get it from Classroom.";
  }
}

for (const box of document.querySelectorAll(".load-file")) {
  loadFile(box);
}
