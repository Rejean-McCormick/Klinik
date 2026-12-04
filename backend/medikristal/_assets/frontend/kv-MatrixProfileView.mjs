import "./k-8a92fa8d1e8841133073.mjs";
import "./k-5b6f74f30f0d1393e1ef.mjs";
import * as $ from "./k-81ef72265b18f116148b.mjs";

var root = $.from_html(`<small> </small>`);
var root_1 = $.from_html(`<th> <!></th>`);
var root_2 = $.from_html(`<td> </td>`);
var root_3 = $.from_html(`<tr><th><button class="text-button"> </button></th><!></tr>`);
var root_4 = $.from_html(`<tr><td>No visible dimensions.</td></tr>`);
var root_5 = $.from_html(`<div class="table-wrap" data-renderer="matrix-profile"><table><caption class="sr-only">Comparison of visible references</caption><thead><tr><th>Reference</th><!></tr></thead><tbody></tbody></table></div>`);

export default function MatrixProfileView($$anchor, $$props) {
	$.push($$props, false);

	const cells = $.mutable_source();
	let data = $.prop($$props, 'data', 8);
	let inspect = $.prop($$props, 'inspect', 8, () => {});
	const value = (v) => typeof v === 'object' ? JSON.stringify(v) : String(v ?? '—');

	$.legacy_pre_effect(() => ($.deep_read_state(data())), () => {
		$.set(cells, (data().cells || []).reduce(
			(m, c) => {
				m[`${c.entityId}|${c.dimensionId}`] = c.value;

				return m;
			},
			{}
		));
	});

	$.legacy_pre_effect_reset();
	$.init();

	var div = root_5();
	var table = $.child(div);
	var thead = $.sibling($.child(table));
	var tr = $.child(thead);
	var node = $.sibling($.child(tr));

	$.each(
		node,
		1,
		() => (
			$.deep_read_state(data()),
			$.untrack(() => data().columns || [])
		),
		$.index,
		($$anchor, col) => {
			var th = root_1();
			var text = $.child(th, true);
			var node_1 = $.sibling(text);

			{
				var consequent = ($$anchor) => {
					var small = root();
					var text_1 = $.only_child(small, true);

					$.template_effect(() => $.set_text(text_1, ($.get(col), $.untrack(() => $.get(col).unit))));
					$.append($$anchor, small);
				};

				$.if(node_1, ($$render) => {
					if (($.get(col), $.untrack(() => $.get(col).unit))) $$render(consequent);
				});
			}

			$.reset(th);
			$.template_effect(() => $.set_text(text, ($.get(col), $.untrack(() => $.get(col).label))));
			$.append($$anchor, th);
		}
	);

	$.reset(tr);
	$.reset(thead);

	var tbody = $.sibling(thead);

	$.each(
		tbody,
		5,
		() => (
			$.deep_read_state(data()),
			$.untrack(() => data().rows || [])
		),
		$.index,
		($$anchor, row) => {
			var tr_1 = root_3();
			var th_1 = $.child(tr_1);
			var button = $.child(th_1);
			var text_2 = $.only_child(button, true);

			$.reset(th_1);

			var node_2 = $.sibling(th_1);

			$.each(
				node_2,
				1,
				() => (
					$.deep_read_state(data()),
					$.untrack(() => data().columns || [])
				),
				$.index,
				($$anchor, col) => {
					var td = root_2();
					var text_3 = $.only_child(td, true);

					$.template_effect(($0) => $.set_text(text_3, $0), [
						() => (
							$.get(cells),
							$.get(row),
							$.get(col),
							$.untrack(() => value($.get(cells)[`${$.get(row).id}|${$.get(col).id}`]))
						)
					]);

					$.append($$anchor, td);
				}
			);

			$.reset(tr_1);
			$.template_effect(() => $.set_text(text_2, ($.get(row), $.untrack(() => $.get(row).label))));
			$.event('click', button, () => inspect()($.get(row).id));
			$.append($$anchor, tr_1);
		},
		($$anchor) => {
			var tr_2 = root_4();

			$.append($$anchor, tr_2);
		}
	);

	$.reset(tbody);
	$.reset(table);
	$.reset(div);
	$.append($$anchor, div);
	$.pop();
}