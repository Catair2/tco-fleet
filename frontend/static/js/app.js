document.addEventListener("DOMContentLoaded", () => {
    const toggle = document.querySelector("[data-nav-toggle]");
    const sidebar = document.querySelector("#sidebar");
    if (toggle && sidebar) {
        const closeMenu = () => {
            sidebar.classList.remove("open");
            toggle.setAttribute("aria-expanded", "false");
        };
        toggle.addEventListener("click", () => {
            const opened = sidebar.classList.toggle("open");
            toggle.setAttribute("aria-expanded", String(opened));
        });
        document.querySelector("[data-nav-close]")?.addEventListener("click", closeMenu);
        sidebar.querySelectorAll("a").forEach((link) => link.addEventListener("click", closeMenu));
        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && sidebar.classList.contains("open")) {
                closeMenu();
                toggle.focus();
            }
        });
    }

    document.querySelectorAll("[data-dismiss]").forEach((button) => {
        button.addEventListener("click", () => button.closest(".message")?.remove());
    });

    document.querySelectorAll("[data-print]").forEach((button) => {
        button.addEventListener("click", () => window.print());
    });

    document.querySelectorAll("[data-back]").forEach((button) => {
        button.addEventListener("click", () => window.history.back());
    });

    const roleSelect = document.querySelector('select[name="role"]');
    const driverField = document.querySelector("[data-driver-field]");
    if (roleSelect && driverField) {
        const driverSelect = driverField.querySelector("select");
        const updateDriverField = () => {
            const isDriver = roleSelect.value === "driver";
            driverField.hidden = !isDriver;
            driverSelect.required = isDriver;
        };
        roleSelect.addEventListener("change", updateDriverField);
        updateDriverField();
    }
});
