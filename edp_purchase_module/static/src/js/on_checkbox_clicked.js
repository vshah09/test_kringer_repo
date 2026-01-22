function on_checkbox_clicked(event) {
    event.stopPropagation(); // add this line to prevent event bubbling
    var checkbox = $(event.currentTarget).find('input[type="checkbox"]');
    checkbox.prop('checked', !checkbox.prop('checked'));
}
