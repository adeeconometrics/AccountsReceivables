/**
 * Table Utilities — shared DataTables helpers for the AR demo frontend.
 * Adapted from TiezAccountingWebApp src/static/js/modules/table-utils.js
 * (bootstrap-grid `dom` and notification helpers removed — this demo uses
 * the standalone DataTables theme and its own `toast()`).
 */

const TableUtils = {
  /**
   * Default DataTable configuration
   */
  defaultConfig: {
    pageLength: 10,
    order: [[0, "desc"]],
    language: {
      search: "Search:",
      lengthMenu: "Show _MENU_ entries",
      info: "Showing _START_ to _END_ of _TOTAL_ entries",
      emptyTable: "No data available",
      paginate: {
        first: "First",
        last: "Last",
        next: "Next",
        previous: "Previous",
      },
    },
    columnDefs: [{ targets: -1, orderable: false }], // Last column (Actions) not sortable
  },

  /**
   * Initialize a DataTable, destroying any previous instance first.
   * @param {string} tableId - Table element ID
   * @param {Object} customOptions - Custom DataTable options
   * @returns {DataTable} - DataTable instance (or null if the table is missing)
   */
  init(tableId, customOptions = {}) {
    const $table = $(`#${tableId}`);
    if (!$table.length) {
      console.warn(`Table #${tableId} not found`);
      return null;
    }

    // Destroy existing DataTable if exists
    if ($.fn.DataTable.isDataTable(`#${tableId}`)) {
      $table.DataTable().destroy();
    }

    const config = { ...this.defaultConfig, ...customOptions };
    return $table.DataTable(config);
  },
};
