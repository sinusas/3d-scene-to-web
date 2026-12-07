// view.js: shows the model.glb you drop on view.html.
// Nothing is uploaded: the browser reads the file from your Mac.

const dropZone = document.getElementById("drop-zone");
const fileInput = document.getElementById("file-input");
const viewer = document.getElementById("viewer");
const scene = document.getElementById("scene");
const fileInfo = document.getElementById("file-info");
const dropMessage = document.getElementById("drop-message");


// Show one file in the viewer
function show(file) {
  if (!file.name.toLowerCase().endsWith(".glb")) {
    dropMessage.textContent = "That's " + file.name + ". Drop your model.glb (from step 2 of the guide).";
    return;
  }
  scene.src = URL.createObjectURL(file);   // a temporary web address for the file on your Mac
  fileInfo.textContent = file.name + ", " + (file.size / 1024 / 1024).toFixed(1) + " MB";
  dropMessage.textContent = "";
  dropZone.hidden = true;
  viewer.hidden = false;
}


// Dropping a file anywhere on the page.
// preventDefault stops Chrome from opening the file in its own tab instead.
document.addEventListener("dragover", function (event) {
  event.preventDefault();
  dropZone.classList.add("dragging");
});

document.addEventListener("dragleave", function () {
  dropZone.classList.remove("dragging");
});

document.addEventListener("drop", function (event) {
  event.preventDefault();
  dropZone.classList.remove("dragging");
  const file = event.dataTransfer.files[0];
  if (file) {
    show(file);
  }
});


// Clicking the box and choosing the file
fileInput.addEventListener("change", function () {
  if (fileInput.files[0]) {
    show(fileInput.files[0]);
  }
});


// The buttons under the viewer
document.getElementById("play-button").addEventListener("click", function () {
  scene.paused ? scene.play() : scene.pause();
});

document.getElementById("picture-button").addEventListener("click", async function () {
  const picture = await scene.toBlob({ mimeType: "image/png" });   // what the viewer shows right now
  const link = document.createElement("a");
  link.href = URL.createObjectURL(picture);
  link.download = "my-scene.png";
  link.click();                                                    // the browser saves it to Downloads
});

document.getElementById("again-button").addEventListener("click", function () {
  fileInput.value = "";
  viewer.hidden = true;
  dropZone.hidden = false;
});
