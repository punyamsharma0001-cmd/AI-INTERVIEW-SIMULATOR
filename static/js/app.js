document.addEventListener("DOMContentLoaded", () => {
    const roleSelect = document.querySelector("#role");
    const customRole = document.querySelector("#custom_role");

    if (roleSelect && customRole) {
        const syncRoleField = () => {
            const isCustom = roleSelect.value === "__custom__";
            customRole.classList.toggle("is-visible", isCustom);
            customRole.required = isCustom;
        };

        roleSelect.addEventListener("change", syncRoleField);
        syncRoleField();
    }

    document.querySelectorAll("textarea").forEach((textarea) => {
        const counter = document.querySelector(`[data-count-for="${textarea.id}"]`);
        const updateCount = () => {
            const words = textarea.value.trim().split(/\s+/).filter(Boolean).length;
            if (counter) {
                counter.textContent = `${words} ${words === 1 ? "word" : "words"}`;
            }
        };

        textarea.addEventListener("input", updateCount);
        updateCount();
    });

    document.querySelectorAll(".bar-fill").forEach((bar) => {
        const percent = Math.max(0, Math.min(100, Number(bar.dataset.percent || 0)));
        requestAnimationFrame(() => {
            bar.style.width = `${percent}%`;
        });
    });
});
