"""All SQL insight queries from the brief, organized by category (30 total)."""

QUERIES = {
    "Property & Pricing Analysis": [
        ("Average listing price by city",
         """SELECT City, ROUND(AVG(Price), 2) AS Avg_Price, COUNT(*) AS Num_Listings
            FROM listings GROUP BY City ORDER BY Avg_Price DESC"""),

        ("Average price per square foot by property type",
         """SELECT Property_Type, ROUND(AVG(Price / Area_sqft), 2) AS Avg_Price_per_SqFt
            FROM listings GROUP BY Property_Type ORDER BY Avg_Price_per_SqFt DESC"""),

        ("Impact of furnishing status on price",
         """SELECT p.Furnishing_Status, ROUND(AVG(l.Price), 2) AS Avg_Price, COUNT(*) AS Num_Listings
            FROM listings l JOIN property_attributes p ON l.Listing_ID = p.Listing_ID
            GROUP BY p.Furnishing_Status ORDER BY Avg_Price DESC"""),

        ("Do properties closer to metro stations command higher prices?",
         """SELECT CASE WHEN p.Metro_Distance_Km <= 2 THEN 'Within 2km'
                        WHEN p.Metro_Distance_Km <= 5 THEN '2-5km'
                        ELSE '5km+' END AS Metro_Distance_Bucket,
                   ROUND(AVG(l.Price / l.Area_sqft), 2) AS Avg_Price_per_SqFt, COUNT(*) AS Num_Listings
            FROM listings l JOIN property_attributes p ON l.Listing_ID = p.Listing_ID
            GROUP BY Metro_Distance_Bucket ORDER BY Avg_Price_per_SqFt DESC"""),

        ("Are rented properties priced differently from non-rented ones?",
         """SELECT CASE WHEN p.Is_Rented = 1 THEN 'Rented' ELSE 'Not Rented' END AS Rental_Status,
                   ROUND(AVG(l.Price), 2) AS Avg_Price, COUNT(*) AS Num_Listings
            FROM listings l JOIN property_attributes p ON l.Listing_ID = p.Listing_ID
            GROUP BY Rental_Status"""),

        ("How do bedrooms and bathrooms affect pricing?",
         """SELECT p.Bedrooms, p.Bathrooms, ROUND(AVG(l.Price), 2) AS Avg_Price, COUNT(*) AS Num_Listings
            FROM listings l JOIN property_attributes p ON l.Listing_ID = p.Listing_ID
            GROUP BY p.Bedrooms, p.Bathrooms ORDER BY p.Bedrooms, p.Bathrooms"""),

        ("Do parking and power backup raise sale prices?",
         """SELECT p.Parking_Available, p.Power_Backup, ROUND(AVG(l.Price), 2) AS Avg_Price, COUNT(*) AS Num_Listings
            FROM listings l JOIN property_attributes p ON l.Listing_ID = p.Listing_ID
            GROUP BY p.Parking_Available, p.Power_Backup ORDER BY Avg_Price DESC"""),

        ("How does year built influence listing price?",
         """SELECT (p.Year_Built / 10) * 10 AS Decade_Built, ROUND(AVG(l.Price), 2) AS Avg_Price, COUNT(*) AS Num_Listings
            FROM listings l JOIN property_attributes p ON l.Listing_ID = p.Listing_ID
            GROUP BY Decade_Built ORDER BY Decade_Built"""),

        ("Cities with the highest average property prices (top 5)",
         """SELECT City, ROUND(AVG(Price), 2) AS Avg_Price
            FROM listings GROUP BY City ORDER BY Avg_Price DESC LIMIT 5"""),

        ("Distribution of properties across price buckets",
         """SELECT CASE WHEN Price < 300000 THEN '<300K'
                        WHEN Price < 600000 THEN '300K-600K'
                        WHEN Price < 1000000 THEN '600K-1M'
                        WHEN Price < 2000000 THEN '1M-2M'
                        ELSE '2M+' END AS Price_Bucket,
                   COUNT(*) AS Num_Listings
            FROM listings GROUP BY Price_Bucket
            ORDER BY MIN(Price)"""),
    ],
    "Sales & Market Performance": [
        ("Average days on market by city",
         """SELECT l.City, ROUND(AVG(s.Days_On_Market), 1) AS Avg_Days_On_Market, COUNT(*) AS Num_Sales
            FROM sales s JOIN listings l ON s.Listing_ID = l.Listing_ID
            GROUP BY l.City ORDER BY Avg_Days_On_Market"""),

        ("Which property types sell the fastest?",
         """SELECT l.Property_Type, ROUND(AVG(s.Days_On_Market), 1) AS Avg_Days_On_Market
            FROM sales s JOIN listings l ON s.Listing_ID = l.Listing_ID
            GROUP BY l.Property_Type ORDER BY Avg_Days_On_Market"""),

        ("Percentage of properties sold above listing price",
         """SELECT ROUND(100.0 * SUM(CASE WHEN s.Sale_Price > l.Price THEN 1 ELSE 0 END) / COUNT(*), 2) AS Pct_Sold_Above_List
            FROM sales s JOIN listings l ON s.Listing_ID = l.Listing_ID"""),

        ("Sale-to-list price ratio by city",
         """SELECT l.City, ROUND(AVG(s.Sale_Price / l.Price), 4) AS Avg_Sale_to_List_Ratio
            FROM sales s JOIN listings l ON s.Listing_ID = l.Listing_ID
            GROUP BY l.City ORDER BY Avg_Sale_to_List_Ratio DESC"""),

        ("Listings that took more than 90 days to sell",
         """SELECT l.Listing_ID, l.City, l.Property_Type, s.Days_On_Market, s.Sale_Date
            FROM sales s JOIN listings l ON s.Listing_ID = l.Listing_ID
            WHERE s.Days_On_Market > 90 ORDER BY s.Days_On_Market DESC"""),

        ("How does metro distance affect time on market?",
         """SELECT CASE WHEN p.Metro_Distance_Km <= 2 THEN 'Within 2km'
                        WHEN p.Metro_Distance_Km <= 5 THEN '2-5km'
                        ELSE '5km+' END AS Metro_Distance_Bucket,
                   ROUND(AVG(s.Days_On_Market), 1) AS Avg_Days_On_Market
            FROM sales s
            JOIN listings l ON s.Listing_ID = l.Listing_ID
            JOIN property_attributes p ON l.Listing_ID = p.Listing_ID
            GROUP BY Metro_Distance_Bucket"""),

        ("Monthly sales trend",
         """SELECT strftime('%Y-%m', Sale_Date) AS Sale_Month, COUNT(*) AS Num_Sales, ROUND(SUM(Sale_Price), 2) AS Total_Revenue
            FROM sales GROUP BY Sale_Month ORDER BY Sale_Month"""),

        ("Listings currently unsold",
         """SELECT l.Listing_ID, l.City, l.Property_Type, l.Price, l.Listed_Date
            FROM listings l
            LEFT JOIN sales s ON l.Listing_ID = s.Listing_ID
            WHERE s.Sale_ID IS NULL
            ORDER BY l.Listed_Date"""),
    ],
    "Agent Performance": [
        ("Agents with the most sales closed",
         """SELECT a.Agent_ID, a.Name, COUNT(s.Sale_ID) AS Sales_Closed
            FROM agents a
            JOIN listings l ON a.Agent_ID = l.Agent_ID
            JOIN sales s ON l.Listing_ID = s.Listing_ID
            GROUP BY a.Agent_ID, a.Name ORDER BY Sales_Closed DESC LIMIT 10"""),

        ("Top agents by total sales revenue",
         """SELECT a.Agent_ID, a.Name, ROUND(SUM(s.Sale_Price), 2) AS Total_Revenue
            FROM agents a
            JOIN listings l ON a.Agent_ID = l.Agent_ID
            JOIN sales s ON l.Listing_ID = s.Listing_ID
            GROUP BY a.Agent_ID, a.Name ORDER BY Total_Revenue DESC LIMIT 10"""),

        ("Agents who close deals fastest",
         """SELECT a.Agent_ID, a.Name, ROUND(AVG(s.Days_On_Market), 1) AS Avg_Days_On_Market
            FROM agents a
            JOIN listings l ON a.Agent_ID = l.Agent_ID
            JOIN sales s ON l.Listing_ID = s.Listing_ID
            GROUP BY a.Agent_ID, a.Name
            HAVING COUNT(*) >= 5
            ORDER BY Avg_Days_On_Market ASC LIMIT 10"""),

        ("Does experience correlate with deals closed?",
         """SELECT Experience_Years, ROUND(AVG(Deals_Closed), 1) AS Avg_Deals_Closed
            FROM agents GROUP BY Experience_Years ORDER BY Experience_Years"""),

        ("Do higher-rated agents close deals faster?",
         """SELECT CASE WHEN Rating >= 4.5 THEN '4.5+'
                        WHEN Rating >= 4.0 THEN '4.0-4.5'
                        WHEN Rating >= 3.5 THEN '3.5-4.0'
                        ELSE '<3.5' END AS Rating_Bucket,
                   ROUND(AVG(Avg_Closing_Days), 1) AS Avg_Closing_Days
            FROM agents GROUP BY Rating_Bucket ORDER BY Rating_Bucket DESC"""),

        ("Average commission earned per agent",
         """SELECT a.Agent_ID, a.Name, a.Commission_Rate,
                   ROUND(SUM(s.Sale_Price) * a.Commission_Rate / 100, 2) AS Est_Commission_Earned
            FROM agents a
            JOIN listings l ON a.Agent_ID = l.Agent_ID
            JOIN sales s ON l.Listing_ID = s.Listing_ID
            GROUP BY a.Agent_ID, a.Name, a.Commission_Rate
            ORDER BY Est_Commission_Earned DESC LIMIT 10"""),

        ("Agents with the most active (unsold) listings",
         """SELECT a.Agent_ID, a.Name, COUNT(l.Listing_ID) AS Active_Listings
            FROM agents a
            JOIN listings l ON a.Agent_ID = l.Agent_ID
            LEFT JOIN sales s ON l.Listing_ID = s.Listing_ID
            WHERE s.Sale_ID IS NULL
            GROUP BY a.Agent_ID, a.Name ORDER BY Active_Listings DESC LIMIT 10"""),
    ],
    "Buyer & Financing Behavior": [
        ("Percentage of buyers: investors vs end users",
         """SELECT Buyer_Type, COUNT(*) AS Num_Buyers, ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM buyers), 2) AS Pct
            FROM buyers GROUP BY Buyer_Type"""),

        ("Cities with the highest loan uptake rate",
         """SELECT l.City, ROUND(100.0 * SUM(b.Loan_Taken) / COUNT(*), 2) AS Loan_Uptake_Pct
            FROM buyers b
            JOIN sales s ON b.Sale_ID = s.Sale_ID
            JOIN listings l ON s.Listing_ID = l.Listing_ID
            GROUP BY l.City ORDER BY Loan_Uptake_Pct DESC"""),

        ("Average loan amount by buyer type",
         """SELECT Buyer_Type, ROUND(AVG(Loan_Amount), 2) AS Avg_Loan_Amount
            FROM buyers WHERE Loan_Taken = 1 GROUP BY Buyer_Type"""),

        ("Most commonly used payment mode",
         """SELECT Payment_Mode, COUNT(*) AS Num_Buyers
            FROM buyers GROUP BY Payment_Mode ORDER BY Num_Buyers DESC"""),

        ("Do loan-backed purchases take longer to close?",
         """SELECT CASE WHEN b.Loan_Taken = 1 THEN 'Loan' ELSE 'No Loan' END AS Financing,
                   ROUND(AVG(s.Days_On_Market), 1) AS Avg_Days_On_Market
            FROM buyers b JOIN sales s ON b.Sale_ID = s.Sale_ID
            GROUP BY Financing"""),
    ],
}


def flat_query_list():
    """Returns [(category, question, sql), ...] for iteration in the UI."""
    return [(cat, q, sql) for cat, items in QUERIES.items() for q, sql in items]
