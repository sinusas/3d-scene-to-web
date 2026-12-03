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
    box.textContent = await response.text();
  } catch (error) {
    box.textContent = "Couldn't load " + box.dataset.file + ". Get it from Classroom.";
  }
}

for (const box of document.querySelectorAll(".load-file")) {
  loadFile(box);
}
