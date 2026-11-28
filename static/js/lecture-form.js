const totalPages = document.getElementById("id_page_count");
const completedPages = document.getElementById("id_completed_pages");
const progress = document.getElementById("id_progress");

const completedField = document.getElementById("field-completed_pages");
const progressField = document.getElementById("field-progress");

function updateProgressFields() {
    const total = Number(totalPages.value);

    if (total > 0) {
        completedField.hidden = false;
        progressField.hidden = true;

        completedPages.max = total;

        const completed = Number(completedPages.value) || 0;

        progress.value = Math.min(
            100,
            Math.max(0, Math.floor(completed / total * 100))
        );

    } else {
        completedField.hidden = true;
        progressField.hidden = false;

        completedPages.value = 0;
        completedPages.removeAttribute("max");
    }
}

totalPages.addEventListener("input", updateProgressFields);
completedPages.addEventListener("input", updateProgressFields);

updateProgressFields();