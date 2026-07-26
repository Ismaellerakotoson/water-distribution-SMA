# Water Distribution Multi-Agent Simulation

## Description

This project is a **Multi-Agent Simulation (MAS)** developed using **NetLogo**. It models the distribution of drinking water through public water points supplied by multiple reservoirs.

The simulation aims to study how households, water managers, and reservoirs interact under different situations, such as normal operating conditions and water shortages.

---

## Features

* Simulation of **3 water reservoirs** serving nearby communities.
* Households move to the nearest water point.
* Queue management at each water point.
* **First Come, First Served (FCFS)** distribution during normal conditions.
* Priority rules for vulnerable households during water shortages.
* Water rationing when resources become limited.
* Household abandonment after excessive waiting time.
* Real-time monitoring of reservoir water levels.

---

## Simulation Scenarios

### Normal Day

* Reservoirs are fully supplied.
* Water is distributed using the **First Come, First Served** rule.
* Most households receive the required amount of water.

### Water Shortage

* Reservoirs start with limited water.
* Priority is given to vulnerable or large households.
* Reservoirs may run out of water before the end of the day.
* Some households leave without receiving water.

---

## Agents

* **Households** – Request and collect water.
* **Managers** – Control water distribution at each water point.
* **Reservoirs** – Store and provide water for distribution.

---

## Technologies

* **NetLogo**
* **Agent-Based Modeling (ABM)**

---

## Purpose

The objective of this project is to explore water distribution strategies, evaluate the effects of resource scarcity, and analyze how different allocation policies influence access to water within a community.

---

## Author

Master's Degree in Internet and Intranet Application Development (EMIT)