
const API = "/api";

const loginPage = document.getElementById("loginPage");
const appPage = document.getElementById("appPage");

let currentUser = null;
let certificateStudents = [];
let allCertificates = [];

function normalizeDepartment(value) {
    return String(value || "")
        .trim()
        .replace(/\s+/g, " ")
        .toLowerCase();
}

function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(";") : [];

    for (const cookie of cookies) {
        const item = cookie.trim();

        if (item.startsWith(name + "=")) {
            return decodeURIComponent(item.substring(name.length + 1));
        }
    }

    return null;
}

async function prepareCSRF() {
    await fetch(`${API}/csrf/`, {
        method: "GET",
        credentials: "same-origin"
    });
}

async function apiRequest(url, options = {}) {
    const headers = {
        ...(options.headers || {})
    };

    if (!(options.body instanceof FormData) && options.body) {
        headers["Content-Type"] = "application/json";
    }

    const method = (options.method || "GET").toUpperCase();

    if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
        const csrfToken = getCookie("csrftoken");

        if (csrfToken) {
            headers["X-CSRFToken"] = csrfToken;
        }
    }

    const response = await fetch(url, {
        ...options,
        method,
        headers,
        credentials: "same-origin"
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(
            data.message || data.error || `Request failed (${response.status})`
        );
    }

    if (data.success === false) {
        throw new Error(data.message || "Operation failed.");
    }

    return data;
}

function getRows(data) {
    if (Array.isArray(data)) return data;
    if (Array.isArray(data.data)) return data.data;
    if (Array.isArray(data.students)) return data.students;
    if (Array.isArray(data.certificates)) return data.certificates;
    if (Array.isArray(data.results)) return data.results;
    return [];
}

function showMessage(message, type = "success") {
    const element = document.getElementById("appMessage");
    element.textContent = message;
    element.className = `message ${type}`;

    window.setTimeout(() => {
        element.textContent = "";
        element.className = "message";
    }, 5000);
}

function showLoginMessage(message, type = "error") {
    const element = document.getElementById("loginMessage");
    element.textContent = message;
    element.className = `message ${type}`;
}

/* Show application */

function showApplication(user) {
    currentUser = user;

    loginPage.classList.add("hidden");
    appPage.classList.remove("hidden");

    const role = String(user.role || "").toUpperCase();
    const name = user.full_name || user.name || user.email || "User";

    document.getElementById("userName").textContent = name;
    document.getElementById("userRole").textContent = role;
    document.getElementById("welcomeName").textContent = name;
    document.getElementById("dashboardRole").textContent = role;

    document.querySelectorAll(".admin-only").forEach(element => {
        if (!element.classList.contains("issuer-only")) {
            element.classList.toggle("hidden", role !== "ADMIN");
        }
    });

    document.querySelectorAll(".issuer-only").forEach(element => {
        element.classList.toggle(
            "hidden",
            role !== "ADMIN" && role !== "ISSUER"
        );
    });

    document.querySelectorAll(".student-only").forEach(element => {
        element.classList.toggle("hidden", role !== "STUDENT");
    });

    const studentCountCard = document.getElementById("studentCountCard");

    if (studentCountCard) {
        studentCountCard.classList.toggle("hidden", role === "STUDENT");
    }

    openSection("dashboard", false);
}

/* Navigation */

const sectionRoutes = {
    dashboard: "/dashboard/",
    students: "/students/",
    certificates: "/certificates/",
    myCertificates: "/my-certificates/",
    verification: "/verification/",
    verificationHistory: "/verification-history/"
};

const routeSections = {
    "/dashboard/": "dashboard",
    "/students/": "students",
    "/certificates/": "certificates",
    "/my-certificates/": "myCertificates",
    "/verification/": "verification",
    "/verification-history/": "verificationHistory"
};

function openSection(sectionName, updateUrl = true) {
    document.querySelectorAll(".content-section").forEach(section => {
        section.classList.add("hidden");
    });

    const section = document.getElementById(`${sectionName}Section`);

    if (!section) return;

    section.classList.remove("hidden");

    document.querySelectorAll(".nav-link").forEach(button => {
        button.classList.toggle(
            "active",
            button.dataset.section === sectionName
        );
    });

    const titles = {
        dashboard: "Dashboard",
        students: "Student Management",
        certificates: "Certificate Management",
        myCertificates: "My Certificates",
        verification: "Verify Certificate",
        verificationHistory: "Verification History"
    };

    document.getElementById("pageTitle").textContent =
        titles[sectionName] || "Dashboard";

    if (updateUrl && sectionRoutes[sectionName]) {
        history.pushState({}, "", sectionRoutes[sectionName]);
    }

    if (sectionName === "dashboard") loadDashboard();
    if (sectionName === "verificationHistory") loadVerificationHistory();
    if (sectionName === "students") loadStudents();
    if (sectionName === "certificates") loadCertificates();
    if (sectionName === "myCertificates") loadMyCertificates();
}

document.querySelectorAll(".nav-link").forEach(button => {
    button.addEventListener("click", () => {
        openSection(button.dataset.section);
    });
});

/* Login */

document.getElementById("loginForm").addEventListener("submit", async event => {
    event.preventDefault();

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    try {
        await prepareCSRF();

        await apiRequest(`${API}/auth/login/`, {
            method: "POST",
            body: JSON.stringify({ email, password })
        });

        const response = await apiRequest(`${API}/auth/me/`);
        const user = response.user || response.data || response;

        if (!user.role) {
            throw new Error("User role was not returned by the server.");
        }

        showLoginMessage("");
        showApplication(user);
        history.pushState({}, "", "/dashboard/");

    } catch (error) {
        showLoginMessage(error.message);
    }
});

/* Restore existing session */

async function restoreSession() {
    try {
        await prepareCSRF();

        const response = await apiRequest(`${API}/auth/me/`);
        const user = response.user || response.data || response;

        if (user.role) {
            showApplication(user);

            const requestedSection = routeSections[window.location.pathname];
            const section = requestedSection || "dashboard";

            if (requestedSection) {
                openSection(section, false);
            }

            if (window.location.pathname !== sectionRoutes[section]) {
                history.replaceState({}, "", sectionRoutes[section]);
            }
        } else {
            loginPage.classList.remove("hidden");
            appPage.classList.add("hidden");
            history.replaceState({}, "", "/login/");
        }
    } catch {
        loginPage.classList.remove("hidden");
        appPage.classList.add("hidden");

        if (window.location.pathname !== "/login/") {
            history.replaceState({}, "", "/login/");
        }
    }
}

/* Dashboard */

async function loadDashboard() {
    if (!currentUser) return;

    const role = String(currentUser.role || "").toUpperCase();

    const studentCountElement = document.getElementById("studentCount");
    const certificateCountElement = document.getElementById("certificateCount");
    const dashboardRoleElement = document.getElementById("dashboardRole");

    dashboardRoleElement.textContent = role || "—";
    studentCountElement.textContent = "—";
    certificateCountElement.textContent = "—";

    try {
        if (role === "STUDENT") {
            const response = await apiRequest(`${API}/certificates/me/`);

            certificateCountElement.textContent =
                getRows(response).length;

            return;
        }

        if (role === "ADMIN" || role === "ISSUER") {
            const [studentResponse, certificateResponse] =
                await Promise.all([
                    apiRequest(`${API}/students/list/`),
                    apiRequest(`${API}/certificates/list/`)
                ]);

            studentCountElement.textContent =
                getRows(studentResponse).length;

            certificateCountElement.textContent =
                getRows(certificateResponse).length;
        }

    } catch (error) {
        console.error("Dashboard loading failed:", error.message);

        studentCountElement.textContent =
            role === "STUDENT" ? "—" : "Unavailable";

        certificateCountElement.textContent = "Unavailable";
    }
}

/* My Certificates */

async function loadMyCertificates() {
    const table = document.getElementById("myCertificatesTable");

    table.innerHTML = `<tr><td colspan="5">Loading...</td></tr>`;

    try {
        const response = await apiRequest(`${API}/certificates/me/`);
        const certificates = getRows(response);

        if (!certificates.length) {
            table.innerHTML =
                `<tr><td colspan="5">No certificates found.</td></tr>`;
            return;
        }

        table.innerHTML = certificates.map(certificate => {
            const status = String(certificate.status || "").toUpperCase();

            const action = status === "ACTIVE"
                ? `<button class="action-btn"
                    data-download="${Number(certificate.id)}">
                    Download
                   </button>`
                : "—";

            return `
                <tr>
                    <td>${escapeHTML(certificate.certificate_number)}</td>
                    <td>${escapeHTML(certificate.certificate_name)}</td>
                    <td>${escapeHTML(certificate.issue_date)}</td>
                    <td class="${status === "ACTIVE" ? "status-active" : "status-revoked"}">
                        ${escapeHTML(status)}
                    </td>
                    <td>${action}</td>
                </tr>
            `;
        }).join("");

    } catch (error) {
        table.innerHTML =
            `<tr><td colspan="5">${escapeHTML(error.message)}</td></tr>`;
    }
}

/* Download student's own certificate */

document.getElementById("myCertificatesTable")
    .addEventListener("click", event => {

        const button = event.target.closest("[data-download]");

        if (!button) return;

        const certificateId = button.dataset.download;

        window.location.href =
            `${API}/certificates/${certificateId}/download/`;
    });

/* Students */

async function loadStudents() {
    const table = document.getElementById("studentsTable");

    table.innerHTML = `<tr><td colspan="5">Loading...</td></tr>`;

    try {
        const response = await apiRequest(`${API}/students/list/`);
        const students = getRows(response);

        if (!students.length) {
            table.innerHTML =
                `<tr><td colspan="5">No students found.</td></tr>`;
            return;
        }

        table.innerHTML = students.map(student => `
            <tr>
                <td>${escapeHTML(student.id)}</td>
                <td>${escapeHTML(student.register_number)}</td>
                <td>${escapeHTML(student.department)}</td>
                <td>${escapeHTML(student.course)}</td>
                <td>${escapeHTML(student.batch_year)}</td>
            </tr>
        `).join("");

    } catch (error) {
        table.innerHTML =
            `<tr><td colspan="5">${escapeHTML(error.message)}</td></tr>`;
    }
}

/* Load students into certificate dropdown */

async function loadStudentsForCertificate() {
    const departmentSelect =
        document.getElementById("certificateDepartmentSelect");

    const batchSelect =
        document.getElementById("certificateBatchSelect");

    const studentSelect =
        document.getElementById("certificateStudentSelect");

    departmentSelect.innerHTML =
        `<option value="">Loading departments...</option>`;

    batchSelect.innerHTML =
        `<option value="">Select Batch Year</option>`;

    studentSelect.innerHTML =
        `<option value="">Select Student</option>`;

    batchSelect.disabled = true;
    studentSelect.disabled = true;

    try {
        const response = await apiRequest(`${API}/students/list/`);

        certificateStudents = getRows(response);

        if (!certificateStudents.length) {
            departmentSelect.innerHTML =
                `<option value="">No students found</option>`;
            return;
        }

        const departmentMap = new Map();

        certificateStudents.forEach(student => {
            const department = String(student.department || "")
                .trim()
                .replace(/\s+/g, " ");

            const key = normalizeDepartment(department);

            if (key && !departmentMap.has(key)) {
                departmentMap.set(key, department);
            }
        });

        const departments = [...departmentMap.values()].sort();

        departmentSelect.innerHTML = `
            <option value="">Select Department</option>
            ${departments.map(department => `
                <option value="${escapeHTML(department)}">
                    ${escapeHTML(department)}
                </option>
            `).join("")}
        `;

    } catch (error) {
        departmentSelect.innerHTML =
            `<option value="">Unable to load departments</option>`;

        showMessage(error.message, "error");
    }
}

/* Department selection */

document.getElementById("certificateDepartmentSelect")
    .addEventListener("change", event => {

        const selectedDepartment = event.target.value;

        const batchSelect =
            document.getElementById("certificateBatchSelect");

        const studentSelect =
            document.getElementById("certificateStudentSelect");

        batchSelect.innerHTML =
            `<option value="">Select Batch Year</option>`;

        studentSelect.innerHTML =
            `<option value="">Select Student</option>`;

        studentSelect.disabled = true;

        if (!selectedDepartment) {
            batchSelect.disabled = true;
            return;
        }

        const departmentStudents = certificateStudents.filter(student =>
            normalizeDepartment(student.department) ===
            normalizeDepartment(selectedDepartment)
        );

        const batchYears = [
            ...new Set(
                departmentStudents.map(student =>
                    String(student.batch_year)
                )
            )
        ].sort();

        batchSelect.innerHTML += batchYears.map(year => `
            <option value="${escapeHTML(year)}">
                ${escapeHTML(year)}
            </option>
        `).join("");

        batchSelect.disabled = false;
    });

/* Batch selection */

document.getElementById("certificateBatchSelect")
    .addEventListener("change", event => {

        const selectedDepartment =
            document.getElementById("certificateDepartmentSelect").value;

        const selectedBatch = event.target.value;

        const studentSelect =
            document.getElementById("certificateStudentSelect");

        studentSelect.innerHTML =
            `<option value="">Select Student</option>`;

        if (!selectedDepartment || !selectedBatch) {
            studentSelect.disabled = true;
            return;
        }

        const filteredStudents = certificateStudents.filter(student =>
            normalizeDepartment(student.department) ===
                normalizeDepartment(selectedDepartment) &&
            String(student.batch_year) === selectedBatch
        );

        if (!filteredStudents.length) {
            studentSelect.innerHTML =
                `<option value="">No students found</option>`;

            studentSelect.disabled = true;
            return;
        }

        studentSelect.innerHTML += filteredStudents.map(student => `
            <option value="${Number(student.id)}">
                ${escapeHTML(student.register_number)} |
                ${escapeHTML(student.full_name)}
            </option>
        `).join("");

        studentSelect.disabled = false;
    });

/* Show and hide student form */

document.getElementById("showStudentForm").addEventListener("click", () => {
    document.getElementById("studentForm").classList.remove("hidden");
});

document.getElementById("cancelStudentForm").addEventListener("click", () => {
    document.getElementById("studentForm").classList.add("hidden");
});

/* Create student account and profile */

document.getElementById("studentForm").addEventListener("submit", async event => {
    event.preventDefault();

    const form = event.currentTarget;
    const formData = new FormData(form);

    const payload = {
        full_name: formData.get("full_name").trim(),
        email: formData.get("email").trim(),
        password: formData.get("password"),
        register_number: formData.get("register_number").trim(),
        department: formData.get("department").trim(),
        course: formData.get("course").trim(),
        batch_year: Number(formData.get("batch_year")),
        date_of_birth: formData.get("date_of_birth") || null
    };

    try {
        const response = await apiRequest(`${API}/students/`, {
            method: "POST",
            body: JSON.stringify(payload)
        });

        form.reset();
        form.classList.add("hidden");

        showMessage(
            `Student account created successfully. User ID: ${response.user_id}`
        );

        loadStudents();
        loadDashboard();

    } catch (error) {
        showMessage(error.message, "error");
    }
});

/* Certificates */

async function loadCertificates() {
    const table = document.getElementById("certificatesTable");

    table.innerHTML = `<tr><td colspan="7">Loading...</td></tr>`;

    try {
        const response = await apiRequest(`${API}/certificates/list/`);

        allCertificates = getRows(response);

        renderCertificates();

    } catch (error) {
        table.innerHTML =
            `<tr><td colspan="7">${escapeHTML(error.message)}</td></tr>`;
    }
}

function renderCertificates() {
    const table = document.getElementById("certificatesTable");

    const filter =
        document.getElementById("certificateStatusFilter")?.value || "ALL";

    const filteredCertificates = allCertificates.filter(certificate => {
        const status = String(certificate.status || "").toUpperCase();

        return filter === "ALL" || status === filter;
    });

    if (!filteredCertificates.length) {
        table.innerHTML =
            `<tr><td colspan="7">No certificates found.</td></tr>`;
        return;
    }

    const role = String(currentUser.role || "").toUpperCase();

    table.innerHTML = filteredCertificates.map(certificate => {
        const status = String(certificate.status || "").toUpperCase();

        const action = status === "ACTIVE" && role === "ADMIN"
            ? `<button class="action-btn"
                data-revoke="${Number(certificate.id)}">
                Revoke
               </button>`
            : "—";

        return `
            <tr>
                <td>${escapeHTML(certificate.id)}</td>
                <td>${escapeHTML(certificate.certificate_number)}</td>
                <td>${escapeHTML(certificate.register_number || certificate.student_id)}</td>
                <td>${escapeHTML(certificate.certificate_name)}</td>
                <td>${escapeHTML(certificate.issue_date)}</td>
                <td class="${status === "ACTIVE" ? "status-active" : "status-revoked"}">
                    ${escapeHTML(status)}
                </td>
                <td>${action}</td>
            </tr>
        `;
    }).join("");
}

/* Certificate status filter */

const certificateStatusFilter = document.getElementById(
    "certificateStatusFilter"
);

if (certificateStatusFilter) {
    certificateStatusFilter.addEventListener("change", renderCertificates);

    // Enhance the existing select with Tom Select when its CDN is loaded.
    if (window.TomSelect && !certificateStatusFilter.tomselect) {
        new TomSelect(certificateStatusFilter, {
            create: false,
            allowEmptyOption: false,
            controlInput: null,
            searchField: [],
            closeAfterSelect: true
        });
    }
}

/* Custom revoke confirmation modal */

const revokeModal = document.getElementById("revokeModal");
const cancelRevokeButton = document.getElementById("cancelRevoke");
const confirmRevokeButton = document.getElementById("confirmRevoke");

let selectedCertificateId = null;

function openRevokeModal(certificateId) {
    selectedCertificateId = certificateId;

    if (!revokeModal) {
        const confirmed = window.confirm(
            "Are you sure you want to revoke this certificate?"
        );

        if (confirmed) {
            revokeSelectedCertificate();
        }

        return;
    }

    revokeModal.classList.remove("hidden");
    document.body.classList.add("modal-open");

    if (confirmRevokeButton) {
        confirmRevokeButton.disabled = false;
        confirmRevokeButton.textContent = "Yes, Revoke";
        confirmRevokeButton.focus();
    }
}

function closeRevokeModal() {
    if (revokeModal) {
        revokeModal.classList.add("hidden");
    }

    document.body.classList.remove("modal-open");
    selectedCertificateId = null;
}

async function revokeSelectedCertificate() {
    if (!selectedCertificateId) return;

    const certificateId = selectedCertificateId;

    if (confirmRevokeButton) {
        confirmRevokeButton.disabled = true;
        confirmRevokeButton.textContent = "Revoking...";
    }

    try {
        await apiRequest(
            `${API}/certificates/${certificateId}/revoke/`,
            {
                method: "POST",
                body: JSON.stringify({})
            }
        );

        closeRevokeModal();
        showMessage("Certificate revoked successfully.");

        await loadCertificates();
        await loadDashboard();

    } catch (error) {
        closeRevokeModal();
        showMessage(error.message, "error");

    } finally {
        if (confirmRevokeButton) {
            confirmRevokeButton.disabled = false;
            confirmRevokeButton.textContent = "Yes, Revoke";
        }
    }
}

if (cancelRevokeButton) {
    cancelRevokeButton.addEventListener("click", closeRevokeModal);
}

if (confirmRevokeButton) {
    confirmRevokeButton.addEventListener("click", revokeSelectedCertificate);
}

if (revokeModal) {
    revokeModal.addEventListener("click", event => {
        if (event.target === revokeModal) {
            closeRevokeModal();
        }
    });
}

document.addEventListener("keydown", event => {
    if (
        event.key === "Escape" &&
        revokeModal &&
        !revokeModal.classList.contains("hidden")
    ) {
        closeRevokeModal();
    }
});

/* Revoke certificate */

document.getElementById("certificatesTable")
    .addEventListener("click", event => {

        const button = event.target.closest("[data-revoke]");

        if (!button) return;

        openRevokeModal(button.dataset.revoke);
    });

/* Show certificate form and load student dropdown */

document.getElementById("showCertificateForm")
    .addEventListener("click", async () => {

        document.getElementById("certificateForm")
            .classList.remove("hidden");

        await loadStudentsForCertificate();
    });

document.getElementById("cancelCertificateForm")
    .addEventListener("click", () => {
        document.getElementById("certificateForm")
            .classList.add("hidden");
    });

/* Issue certificate */

document.getElementById("certificateForm")
    .addEventListener("submit", async event => {

        event.preventDefault();

        const form = event.currentTarget;
        const formData = new FormData(form);

        const selectedStudent =
            document.getElementById("certificateStudentSelect");

        if (!selectedStudent.value) {
            showMessage("Please select a student.", "error");
            return;
        }

        const certificateFile = formData.get("certificate_file");

        if (!certificateFile || !certificateFile.size) {
            showMessage("Please select a certificate PDF file.", "error");
            return;
        }

        const payload = new FormData();

        payload.append("student_id", selectedStudent.value);
        payload.append(
            "certificate_name",
            formData.get("certificate_name").trim()
        );
        payload.append(
            "issuing_organization",
            formData.get("issuing_organization").trim()
        );
        payload.append("issue_date", formData.get("issue_date"));
        payload.append("certificate_file", certificateFile);

        try {
            const response = await apiRequest(
                `${API}/certificates/issue/`,
                {
                    method: "POST",
                    body: payload
                }
            );

            form.reset();
            form.classList.add("hidden");

            showMessage(
                `Certificate issued successfully. Certificate Number: ${response.certificate_number}`
            );

            loadCertificates();
            loadDashboard();

        } catch (error) {
            showMessage(error.message, "error");
        }
    });

/* Verification History */

async function loadVerificationHistory() {
    const table = document.getElementById(
        "verificationHistoryTable"
    );

    table.innerHTML =
        `<tr><td colspan="5">Loading history...</td></tr>`;

    try {
        const response = await apiRequest(
            `${API}/verification/history/`
        );

        const records = Array.isArray(response.history)
            ? response.history
            : [];

        if (!records.length) {
            table.innerHTML =
                `<tr><td colspan="5">No verification history found.</td></tr>`;
            return;
        }

        table.innerHTML = records.map(record => {
            const status = String(
                record.verification_status || ""
            ).toUpperCase();

            const statusLabels = {
                VALID: "VALID",
                INVALID: "INVALID",
                REVOKED: "REVOKED",
                NOT_FOUND: "NOT FOUND"
            };

            const statusClasses = {
                VALID: "verification-valid",
                INVALID: "verification-invalid",
                REVOKED: "verification-revoked",
                NOT_FOUND: "verification-not-found"
            };

            const statusLabel = statusLabels[status] || status;
            const statusClass = statusClasses[status] || "verification-invalid";

            return `
                <tr>
                    <td>${escapeHTML(record.id)}</td>
                    <td>${escapeHTML(record.certificate_number)}</td>
                    <td class="verification-status-cell">
                        <span class="verification-badge ${statusClass}">
                            <span class="verification-status-dot"></span>
                            ${escapeHTML(statusLabel || "UNKNOWN")}
                        </span>
                    </td>
                    <td>${escapeHTML(record.verification_message)}</td>
                    <td>
                        ${escapeHTML(
                            record.verified_at
                                ? new Date(record.verified_at).toLocaleString()
                                : "—"
                        )}
                    </td>
                </tr>
            `;
        }).join("");

    } catch (error) {
        table.innerHTML = `
            <tr>
                <td colspan="5">
                    ${escapeHTML(error.message)}
                </td>
            </tr>
        `;
    }
}

/* Certificate Verification */

document.getElementById("verificationForm").addEventListener(
    "submit",
    async event => {

        event.preventDefault();

        const form = event.currentTarget;

        const resultElement = document.getElementById(
            "verificationResult"
        );

        const verifyButton = form.querySelector(
            'button[type="submit"]'
        );

        const certificateNumber = document.getElementById(
            "verifyNumber"
        ).value.trim();

        const certificateFile = document.getElementById(
            "verifyFile"
        ).files[0];

        if (!certificateNumber) {
            resultElement.textContent =
                "Please enter a certificate number.";
            return;
        }

        if (!certificateFile) {
            resultElement.textContent =
                "Please upload the certificate PDF.";
            return;
        }

        if (certificateFile.size > 10 * 1024 * 1024) {
            resultElement.textContent =
                "PDF size must not exceed 10 MB.";
            return;
        }

        const formData = new FormData();

        formData.append("certificate_number", certificateNumber);
        formData.append("certificate_file", certificateFile);

        verifyButton.disabled = true;
        verifyButton.textContent = "Verifying...";

        resultElement.className = "message";
        resultElement.textContent =
            "Checking certificate authenticity and blockchain integrity...";

        try {
            const response = await apiRequest(
                `${API}/certificates/verify/`,
                {
                    method: "POST",
                    body: formData
                }
            );

            const verification = response.verification;

            if (!verification) {
                throw new Error(
                    "Invalid verification response from server."
                );
            }

            const status = String(
                verification.status || ""
            ).toUpperCase();

            const statusMessages = {
                VALID: "Certificate is authentic.",
                INVALID: "Certificate verification failed.",
                REVOKED: "This certificate has been revoked.",
                NOT_FOUND: "Certificate number was not found."
            };

            const statusClasses = {
                VALID: "success",
                INVALID: "error",
                REVOKED: "error",
                NOT_FOUND: "error"
            };

            resultElement.className =
                `message ${statusClasses[status] || "error"}`;

            resultElement.replaceChildren();

            const heading = document.createElement("h3");
            heading.textContent =
                statusMessages[status] || "Verification failed.";

            const statusText = document.createElement("p");
            statusText.textContent = `Status: ${status || "UNKNOWN"}`;

            const messageText = document.createElement("p");
            messageText.textContent =
                verification.message || "No additional information.";

            resultElement.append(
                heading,
                statusText,
                messageText
            );

        } catch (error) {
            resultElement.className = "message error";
            resultElement.textContent = error.message;

        } finally {
            verifyButton.disabled = false;
            verifyButton.textContent = "Verify Certificate";
        }
    }
);

/* Logout */

document.getElementById("logoutButton")
    .addEventListener("click", async () => {

        try {
            await apiRequest(`${API}/auth/logout/`, {
                method: "POST",
                body: JSON.stringify({})
            });

        } catch (error) {
            console.error("Logout request:", error.message);
        }

        currentUser = null;

        appPage.classList.add("hidden");
        loginPage.classList.remove("hidden");

        history.replaceState({}, "", "/login/");

        document.getElementById("loginForm").reset();

        await prepareCSRF();
    });

/* Browser Back and Forward navigation */

window.addEventListener("popstate", () => {
    const path = window.location.pathname;

    if (path === "/login/") {
        appPage.classList.add("hidden");
        loginPage.classList.remove("hidden");
        return;
    }

    const section = routeSections[path];

    if (section && currentUser) {
        loginPage.classList.add("hidden");
        appPage.classList.remove("hidden");
        openSection(section, false);
    } else if (!currentUser) {
        history.replaceState({}, "", "/login/");
        loginPage.classList.remove("hidden");
        appPage.classList.add("hidden");
    }
});

/* Prevent API data from being interpreted as HTML */

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

/* Password visibility toggle */

document.getElementById("togglePassword")
    .addEventListener("click", () => {

        const passwordInput = document.getElementById("password");
        const eyeIcon = document.getElementById("eyeIcon");

        const isHidden = passwordInput.type === "password";

        passwordInput.type = isHidden ? "text" : "password";

        eyeIcon.innerHTML = isHidden
            ? `
                <path d="M3 3l18 18"/>
                <path d="M10.6 10.6a2 2 0 002.8 2.8"/>
                <path d="M9.9 5.2A10.5 10.5 0 0112 5c6.5 0 10 7 10 7a15 15 0 01-4 4.5"/>
                <path d="M6.2 6.2C3.5 8 2 12 2 12s3.5 7 10 7a10.5 10.5 0 004-.8"/>
            `
            : `
                <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/>
                <circle cx="12" cy="12" r="3"/>
            `;

        document.getElementById("togglePassword")
            .setAttribute(
                "aria-label",
                isHidden ? "Hide password" : "Show password"
            );
    });

/* Start */

restoreSession();
