document.addEventListener("DOMContentLoaded", () => {
    // Ask before destructive actions (forms marked with data-confirm).
    // If the form also has data-confirm-when="Cancelled", we only ask when
    // that option is the one selected in the form's <select>.
    document.querySelectorAll("form[data-confirm]").forEach((form) => {
        form.addEventListener("submit", (event) => {
            const trigger = form.dataset.confirmWhen;
            if (trigger) {
                const select = form.querySelector("select");
                if (!select || select.value !== trigger) {
                    return;
                }
            }
            if (!window.confirm(form.dataset.confirm)) {
                event.preventDefault();
            }
        });
    });

    // Image picker: reject files over 2 MB and show a preview of the new image.
    const input = document.getElementById("image");
    const preview = document.getElementById("image-preview");

    if (input && preview) {
        const MAX_BYTES = 2 * 1024 * 1024;

        input.addEventListener("change", () => {
            const file = input.files[0];
            if (!file) {
                preview.hidden = true;
                return;
            }
            if (file.size > MAX_BYTES) {
                window.alert("That image is larger than 2 MB. Please choose a smaller one.");
                input.value = "";
                preview.hidden = true;
                return;
            }
            preview.src = URL.createObjectURL(file);
            preview.hidden = false;
        });
    }
});