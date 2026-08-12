<?php
/**
 * Plugin Name: REST API Support for Rank Math Meta
 * Description: Exposes Rank Math SEO meta fields (focus keyword, SEO title,
 *               meta description) to the WordPress REST API so they can be
 *               read and written through wp-json, e.g. by the
 *               wordpress-publish scripts.
 *
 * Install as a must-use plugin: upload this file to wp-content/mu-plugins/
 * (create that folder if it doesn't exist yet). No activation needed —
 * mu-plugins load automatically.
 */

if (!defined('ABSPATH')) {
    exit;
}

add_action('init', function () {
    $post_types = ['post', 'page'];
    $fields = [
        'rank_math_focus_keyword',
        'rank_math_title',
        'rank_math_description',
    ];

    foreach ($post_types as $post_type) {
        foreach ($fields as $field) {
            register_post_meta($post_type, $field, [
                'show_in_rest'  => true,
                'single'        => true,
                'type'          => 'string',
                'auth_callback' => function () {
                    return current_user_can('edit_posts');
                },
            ]);
        }
    }
});
