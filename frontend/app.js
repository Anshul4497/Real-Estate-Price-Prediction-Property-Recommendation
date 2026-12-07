const API = "http://127.0.0.1:8000";

// Format numbers
const fmt = (value) => {
    if (value === null || value === undefined || value === "") {
        return "—";
    }

    return Number(value).toLocaleString("en-IN", {
        maximumFractionDigits: 2
    });
};


// Format recommendation table values
function formatCell(value, column) {

    if (value === null || value === undefined) {
        return "—";
    }

    // Round budget_match to 2 decimal places
    if (column === "budget_match") {
        return Number(value).toFixed(2);
    }

    // Format other numeric values
    if (typeof value === "number") {
        return fmt(value);
    }

    return value;
}


// TAB NAVIGATION
document.querySelectorAll(".tab").forEach(button => {

    button.addEventListener("click", () => {

        document.querySelectorAll(".tab").forEach(tab => {
            tab.classList.remove("active");
        });

        button.classList.add("active");

        document.querySelectorAll(".panel").forEach(panel => {
            panel.classList.add("hidden");
        });

        document.getElementById(button.dataset.tab)
            .classList.remove("hidden");

    });

});


// ANALYTICS MODULE
let sectorChart = null;

async function loadAnalytics() {

    try {

        const [analyticsResponse, sectorResponse] =
            await Promise.all([
                fetch(`${API}/analytics`),
                fetch(`${API}/analytics/sectors`)
            ]);

        if (!analyticsResponse.ok || !sectorResponse.ok) {
            throw new Error("API not ready");
        }

        const data = await analyticsResponse.json();
        const sectors = await sectorResponse.json();

        // KPI CARDS
        const items = [
            ["Properties", fmt(data.property_count)],
            ["Average price", fmt(data.average_price)],
            ["Median price", fmt(data.median_price)],
            ["Median price / sq.ft.", fmt(data.median_price_per_sqft)],
            ["Sectors", fmt(data.sector_count)]
        ];

        document.getElementById("kpis").innerHTML =
            items.map(([key, value]) => `
                <div class="kpi">
                    ${key}
                    <strong>${value}</strong>
                </div>
            `).join("");


        // SECTOR CHART
        const chartElement = document.getElementById("sectorChart");

        if (sectorChart) {
            sectorChart.destroy();
        }

        sectorChart = new Chart(chartElement, {
            type: "bar",

            data: {
                labels: sectors.map(item => item.sector),

                datasets: [{
                    label: "Median price",
                    data: sectors.map(item => item.median_price)
                }]
            },

            options: {
                responsive: true,

                plugins: {
                    legend: {
                        display: false
                    }
                }
            }
        });

    }

    catch (error) {

        document.getElementById("kpis").innerHTML =
            `<p>Unable to load analytics. Check whether the backend is running.</p>`;

        console.error("Analytics error:", error);

    }

}


// PRICE PREDICTION MODULE
document.getElementById("predictForm")
    .addEventListener("submit", async (event) => {

        event.preventDefault();

        const form = new FormData(event.target);

        const data = Object.fromEntries(form.entries());

        // Convert numerical inputs
        [
            "area",
            "bedRoom",
            "bathroom",
            "floorNum",
            "furnishing_type"
        ].forEach(key => {

            if (data[key] === "") {
                delete data[key];
            } else if (data[key] !== undefined) {
                data[key] = Number(data[key]);
            }

        });


        const resultElement =
            document.getElementById("predictionResult");

        resultElement.textContent = "Calculating prediction...";

        try {

            const response = await fetch(`${API}/predict`, {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(data)

            });


            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.detail || "Prediction failed"
                );
            }


            const priceInCrores = Number(result.predicted_price);

resultElement.textContent =
    `Estimated Property Price: ₹${priceInCrores.toFixed(2)} Crore`;

        }

        catch (error) {

            resultElement.textContent = error.message;

            console.error("Prediction error:", error);

        }

    });


// PROPERTY RECOMMENDATION MODULE
document.getElementById("recommendForm")
    .addEventListener("submit", async (event) => {

        event.preventDefault();

        const form = new FormData(event.target);

        const query = new URLSearchParams();

        // Collect form values
        for (const [key, value] of form.entries()) {

    if (value !== "") {

        let newValue = value.trim();

        // Normalize sector format
        if (key === "sector") {
            newValue = newValue.toLowerCase();

            if (!newValue.startsWith("sector")) {
                newValue = "sector " + newValue;
            }
        }

        query.set(key, newValue);
    }

}


        const resultsElement =
            document.getElementById("recommendationResults");

        resultsElement.innerHTML = "<p>Finding matching properties...</p>";


        try {

            const response = await fetch(
                `${API}/recommend?${query.toString()}`
            );

            const data = await response.json();


            if (!response.ok) {
                throw new Error(
                    data.detail || "Recommendation request failed"
                );
            }


            // Check whether recommendations exist
            if (
                !data.recommendations ||
                data.recommendations.length === 0
            ) {

                resultsElement.innerHTML = `
                    <p>No matching properties found.</p>
                    <p>Try increasing your maximum budget or changing your filters.</p>
                `;

                return;

            }


            // Get table columns
            const columns = Object.keys(data.recommendations[0]);


            // Create recommendation table
            resultsElement.innerHTML = `

                <div class="table-container">

                    <table>

                        <thead>

                            <tr>

                                ${columns.map(column => `
                                    <th>${column}</th>
                                `).join("")}

                            </tr>

                        </thead>


                        <tbody>

                            ${data.recommendations.map(row => `

                                <tr>

                                    ${columns.map(column => `
                                        <td>
                                            ${formatCell(row[column], column)}
                                        </td>
                                    `).join("")}

                                </tr>

                            `).join("")}

                        </tbody>

                    </table>

                </div>

            `;

        }

        catch (error) {

            resultsElement.innerHTML =
                `<p>Error: ${error.message}</p>`;

            console.error("Recommendation error:", error);

        }

    });


// LOAD ANALYTICS WHEN PAGE OPENS
loadAnalytics();