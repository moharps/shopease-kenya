// Tell the CSS that JavaScript is available. Used to hide the cart
// "Update" buttons and to collapse the mobile menu.
document.documentElement.classList.add("js");

document.addEventListener("DOMContentLoaded", () => {
    // Cart: submit the quantity form as soon as the number changes.
    document.querySelectorAll(".qty-input").forEach((input) => {
        input.addEventListener("change", () => {
            if (input.checkValidity()) {
                input.form.requestSubmit();
            }
        });
    });

    // Mobile menu: open and close with the Menu button; Escape also closes it.
    const toggle = document.querySelector(".nav-toggle");
    const nav = document.getElementById("site-nav");

    if (toggle && nav) {
        const setOpen = (open) => {
            nav.classList.toggle("open", open);
            toggle.setAttribute("aria-expanded", String(open));
        };

        toggle.addEventListener("click", () => {
            setOpen(!nav.classList.contains("open"));
        });

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                setOpen(false);
            }
        });
    }

    // Success messages fade away after 5 seconds. Warnings and errors stay.
    document.querySelectorAll(".flash-success").forEach((message) => {
        setTimeout(() => {
            message.classList.add("fade-out");
            setTimeout(() => message.remove(), 500);
        }, 5000);
    });
});